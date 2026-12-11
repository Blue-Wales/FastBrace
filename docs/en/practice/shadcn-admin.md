# shadcn-admin Integration

FastBrace is **frontend-agnostic** and works just as smoothly with modern React dashboards as with Vue admin templates. This guide walks through integrating [shadcn-admin](https://github.com/satnaing/shadcn-admin) (React + TypeScript + Tailwind CSS + shadcn/ui + TanStack Router + Zustand) with FastBrace: API client setup, TanStack Router auth guards, dynamic sidebar `navGroups`, and button-level permissions.


## Prerequisites

| Dependency | Version                                          | Notes                       |
| ---------- | ------------------------------------------------ | --------------------------- |
| Node.js    | 20+                                              | Build environment           |
| pnpm       | 9+                                               | Recommended package manager |
| Backend    | See [Getting Started](/en/intro/getting-started) | MySQL / Redis / uv          |

## Step 1: Start FastBrace

```bash
# 1. Initialize database tables and default super-admin user
uv run python scripts/init_database.py

# 2. Initialize permission resources and frontend route metadata
uv run python scripts/permission_init.py

# 3. Start the API server
uv run python main.py server api
```

Open `http://127.0.0.1:8000/docs` to verify Swagger UI is reachable.

## Step 2: Configure Vite Proxy & API Client

Clone and start `shadcn-admin`:

```bash
git clone https://github.com/satnaing/shadcn-admin.git
cd shadcn-admin
pnpm install
pnpm dev
```

Add the `/api` proxy in `vite.config.ts`:

```ts
server: {
  proxy: {
    '/api': {
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api/, ''),
    },
  },
}
```

### Response Protocol Adaptation

| Endpoint Type                                               | FastBrace Response Shape                                                  | Adaptation                                                  |
| ----------------------------------------------------------- | ------------------------------------------------------------------------- | ----------------------------------------------------------- |
| Standard business APIs (`/permissions/**`, `/users/**`)     | `{"code": 200, "message": "success", "data": ...}`                        | Validate `code === 200` and unwrap `payload.data`           |
| Auth endpoints (`/login`, `/refresh-token`, `/switch-role`) | Flat JSON: `{"code": 200, "access_token": "...", "refresh_token": "..."}` | Return `payload` directly when `payload.data === undefined` |

Create `src/lib/api-client.ts`:

```ts
import axios from 'axios';
import { useAuthStore } from '@/stores/auth-store';

export const apiClient = axios.create({
  baseURL: '/api',
  timeout: 15000,
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().auth.accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use((response) => {
  const payload = response.data;
  if (payload && payload.code === 200) {
    return payload.data !== undefined ? payload.data : payload;
  }
  return Promise.reject(new Error(payload?.message || 'Request failed'));
});
```

## Step 3: Login & TanStack Router Auth Guard

`shadcn-admin` manages auth state with **Zustand** (`src/stores/auth-store.ts`) and protects dashboard routes via TanStack Router's `beforeLoad` hook in `src/routes/_authenticated/route.tsx`.

### 1. Login Function

```ts
interface LoginResponse {
  code: number;
  access_token: string;
  refresh_token: string;
}

export async function loginWithFastBrace(username: string, password: string) {
  const res = await apiClient.post<any, LoginResponse>('/login', {
    username,
    password,
  });
  useAuthStore.getState().auth.setAccessToken(res.access_token);
  localStorage.setItem('fastbrace_refresh_token', res.refresh_token);
  return res;
}
```

> If backend RSA encryption is enabled (see [Encryption](/en/advanced/encryption)), fetch `GET /api/security/public-key` to encrypt `password` before submitting.

### 2. Protected Layout Guard

```tsx
import { createFileRoute, redirect } from '@tanstack/react-router';
import { useAuthStore } from '@/stores/auth-store';

export const Route = createFileRoute('/_authenticated')({
  beforeLoad: ({ location }) => {
    const { accessToken } = useAuthStore.getState().auth;
    if (!accessToken) {
      throw redirect({
        to: '/sign-in',
        search: { redirect: location.href },
      });
    }
  },
});
```

## Step 4: Dynamic Sidebar Menus & Button Permissions

Because `shadcn-admin` uses **TanStack Router file-based routing** (`src/routes/_authenticated/**`) paired with centralized sidebar config (`src/components/layout/data/sidebar-data.ts`), the cleanest integration pattern is:

1. Keep type-safe file routes in `src/routes/_authenticated/`;
1. Fetch `GET /api/permissions/user/detailed` after login to dynamically build `navGroups` for the sidebar;
1. Collect all `action[].code` entries into a Zustand store and gate UI actions with a `<Can>` component.

### 1. Field Mapping

| FastBrace Field | shadcn-admin Field  | Description                                                  |
| --------------- | ------------------- | ------------------------------------------------------------ |
| `name`          | `title`             | Sidebar item label                                           |
| `route_path`    | `url`               | Target route path under `src/routes/_authenticated/`         |
| `icon`          | `icon`              | Mapped to a `lucide-react` component via `ICON_MAP`          |
| `sort_order`    | Array order         | Pre-sorted by `(sort_order, entity_id)` from the backend     |
| `is_hidden`     | Filter              | Skip items where `is_hidden === true`                        |
| `meta.group`    | `navGroups[].title` | Sidebar group heading                                        |
| `meta.badge`    | `badge`             | Optional badge text                                          |
| `children`      | `items`             | Collapsible child menu items                                 |
| `action[].code` | `permissionCodes`   | Button-level permission codes, e.g. `UserManage.Account:Add` |

### 2. Sidebar Adapter & Icon Map

Create `src/lib/fastbrace-menu-adapter.ts`:

```ts
import {
  Building2,
  Folder,
  LayoutDashboard,
  ShieldCheck,
  UserCog,
  Users,
  type LucideIcon,
} from 'lucide-react';
import type { NavGroup, NavItem } from '@/components/layout/types';

export interface FastBracePermissionNode {
  code: string;
  name: string;
  route_path?: string | null;
  icon?: string | null;
  is_hidden?: boolean;
  meta?: Record<string, any> | null;
  children?: FastBracePermissionNode[];
  action?: FastBracePermissionNode[];
}

const ICON_MAP: Record<string, LucideIcon> = {
  'lucide:layout-dashboard': LayoutDashboard,
  'lucide:users': Users,
  'lucide:user-cog': UserCog,
  'lucide:shield-check': ShieldCheck,
  'lucide:building-2': Building2,
};

function toNavItem(node: FastBracePermissionNode): NavItem {
  const icon = (node.icon && ICON_MAP[node.icon]) || Folder;
  const visibleChildren = (node.children || []).filter((c) => !c.is_hidden);

  if (visibleChildren.length > 0) {
    return {
      title: node.name,
      icon,
      items: visibleChildren.map((child) => ({
        title: child.name,
        url: (child.route_path || '/') as any,
        icon: (child.icon && ICON_MAP[child.icon]) || undefined,
      })),
    };
  }

  return {
    title: node.name,
    url: (node.route_path || '/') as any,
    icon,
    badge: node.meta?.badge,
  };
}

export function transformToShadcnNavGroups(nodes: FastBracePermissionNode[]): NavGroup[] {
  const groupMap = new Map<string, NavItem[]>();

  for (const node of nodes) {
    if (node.is_hidden) continue;
    const groupTitle = node.meta?.group || 'General';
    const items = groupMap.get(groupTitle) || [];
    items.push(toNavItem(node));
    groupMap.set(groupTitle, items);
  }

  return Array.from(groupMap.entries()).map(([title, items]) => ({
    title,
    items,
  }));
}

export function extractPermissionCodes(nodes: FastBracePermissionNode[]): string[] {
  const codes: string[] = [];
  const walk = (list: FastBracePermissionNode[]) => {
    for (const item of list) {
      codes.push(item.code);
      item.action?.forEach((act) => codes.push(act.code));
      if (item.children?.length) walk(item.children);
    }
  };
  walk(nodes);
  return codes;
}
```

### 3. Button-Level Permission Component

```tsx
import type { ReactNode } from 'react';
import { usePermissionStore } from '@/stores/permission-store';

export function Can({ code, children }: { code: string; children: ReactNode }) {
  const codes = usePermissionStore((s) => s.codes);
  if (!codes.includes(code)) return null;
  return <>{children}</>;
}

// Usage:
// <Can code="UserManage.Account:Add">
//   <Button>Create Account</Button>
// </Can>
```

## Step 5: Feature Integration & Deployment

1. Build new backend modules with [Skill](/en/advanced/engineering/skill), register `route_path`, `icon`, and `meta.group` in `infrastructure/utils/permission_constants.py`, and run `uv run python scripts/permission_init.py --force-recreate`;
1. Create matching TanStack Router files under `src/routes/_authenticated/` (e.g. `system/account.tsx`) and register any new icons in `ICON_MAP`;
1. Serve the `dist/` build and proxy `/api/` to FastBrace via Nginx. See [Deployment Guide](/en/advanced/engineering/deployment-guide).

## Troubleshooting

### 1. Clicking a sidebar item leads to 404

Ensure every `route_path` configured in `permission_constants.py` has a matching file route under `src/routes/_authenticated/`.

### 2. Sidebar icons fall back to a generic folder icon

Register the backend `icon` string (e.g. `lucide:users`) in `ICON_MAP` with its corresponding `lucide-react` component.

### 3. Permissions reset on page refresh

Fetch `GET /api/permissions/user/detailed` via TanStack Query when `_authenticated/route.tsx` or `AppSidebar` mounts so `navGroups` and `permissionCodes` rehydrate automatically.

## Next Steps

- Backend permission design: [Permission System](/en/advanced/permission)
- Other frontend integrations: [Vben Admin](/en/practice/vben-admin), [Pure Admin](/en/practice/pure-admin), [Arco Design Pro](/en/practice/arco-admin)
- AI-assisted development: [Skill](/en/advanced/engineering/skill), [MCP](/en/advanced/engineering/mcp)
