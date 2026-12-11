# Arco Design Pro (Vue) Integration

FastBrace is designed as a **frontend-agnostic** backend framework. This guide explains how to integrate it with [Arco Design Pro Vue](https://arco.design/vue/docs/pro/permission) (Vue 3 + Arco Design + TypeScript + Vite), covering response interceptor adaptation, JWT login, server-driven dynamic menus (`menuFromServer`), and button-level permissions.


## Prerequisites

| Dependency | Version                                          | Notes              |
| ---------- | ------------------------------------------------ | ------------------ |
| Node.js    | 18+ (20+ recommended)                            | Build environment  |
| pnpm / npm | pnpm 8+ recommended                              | Package manager    |
| Backend    | See [Getting Started](/en/intro/getting-started) | MySQL / Redis / uv |

## Step 1: Start FastBrace

```bash
# 1. Initialize database tables and default super-admin user
uv run python scripts/init_database.py

# 2. Initialize permission resources and frontend route metadata
uv run python scripts/permission_init.py

# 3. Start the API server
uv run python main.py server api
```

Open `http://127.0.0.1:8000/docs` to verify Swagger UI is available.

## Step 2: Configure Vite Proxy & Response Adapter

Scaffold and start Arco Design Pro Vue:

```bash
npm init arco-design-pro my-arco-admin
cd my-arco-admin
pnpm install
pnpm dev
```

Configure the `/api` proxy in `config/vite.config.dev.ts`:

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

Arco Design Pro Vue checks `res.code === 20000` by default in `src/api/interceptor.ts`. FastBrace uses `code === 200`:

| Endpoint Type                                               | FastBrace Response Shape                                                  | Adaptation                                                                  |
| ----------------------------------------------------------- | ------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Standard business APIs                                      | `{"code": 200, "message": "success", "data": ...}`                        | Change success check from `20000` to `200`, read `res.message \|\| res.msg` |
| Auth endpoints (`/login`, `/refresh-token`, `/switch-role`) | Flat JSON: `{"code": 200, "access_token": "...", "refresh_token": "..."}` | No outer `data` wrapper; return `res` directly when `res.code === 200`      |

Update `src/api/interceptor.ts`:

```ts
axios.interceptors.response.use(
  (response) => {
    const res = response.data;
    if (res.code !== 200) {
      Message.error({
        content: res.message || res.msg || 'Request failed',
        duration: 5 * 1000,
      });
      if (res.code === 401) {
        // Redirect to login or trigger /refresh-token
      }
      return Promise.reject(new Error(res.message || 'Error'));
    }
    return res;
  },
  (error) => Promise.reject(error),
);
```

## Step 3: Integrate Login & Auth

```ts
// src/api/user.ts
import axios from 'axios';

export interface LoginData {
  username: string;
  password: string;
  role_id?: number;
}

export interface FastBraceLoginRes {
  code: number;
  access_token: string;
  refresh_token: string;
}

export function login(data: LoginData) {
  return axios.post<any, FastBraceLoginRes>('/api/login', data);
}

export function logout(refreshToken: string) {
  return axios.post('/api/logout', { refresh_token: refreshToken });
}

export function getUserInfo() {
  return axios.get('/api/users/me');
}
```

1. Store `res.access_token` via `setToken()` in `src/store/modules/user/index.ts`, and persist `res.refresh_token` for refresh/logout;
1. `src/api/interceptor.ts` already attaches `Authorization: Bearer <token>`;
1. When backend RSA is enabled, fetch `GET /api/security/public-key` to encrypt `password` before login (see [Encryption](/en/advanced/encryption)).

## Step 4: Server-Driven Menus & Permissions

Per the [Arco Design Pro Vue Permission Guide](https://arco.design/vue/docs/pro/permission), enable server-driven menus so FastBrace controls the sidebar tree.

### 1. Enable `menuFromServer`

In `src/config/settings.json`:

```json
{
  "menuFromServer": true
}
```

### 2. Field Mapping

| FastBrace Field        | Arco Design Pro Vue Field | Description                                                         |
| ---------------------- | ------------------------- | ------------------------------------------------------------------- |
| `route_path`           | `path`                    | Route path (e.g. `/system/account`)                                 |
| `route_name`           | `name`                    | Unique route name matching local route definitions                  |
| `component`            | `component`               | Map `LAYOUT` to `DEFAULT_LAYOUT`; leaf nodes map to view components |
| `redirect`             | `redirect`                | Directory redirect path                                             |
| `meta.locale` / `name` | `meta.locale`             | i18n key (or plain title `name` if not using i18n)                  |
| `icon`                 | `meta.icon`               | Menu icon                                                           |
| `sort_order`           | `meta.order`              | Menu sort order (ascending)                                         |
| `is_hidden`            | `meta.hideInMenu`         | Hide in sidebar                                                     |
| `keep_alive`           | `meta.ignoreCache`        | Inverted: `!keep_alive`                                             |
| `meta.requiresAuth`    | `meta.requiresAuth`       | Require authentication (default `true`)                             |
| `children`             | `children`                | Nested submenu nodes                                                |
| `action[].code`        | Custom permission codes   | Used by extended `v-permission` directive or `usePermission` hook   |

### 3. `getMenuList` Adapter

```ts
import axios from 'axios';
import type { RouteRecordNormalized } from 'vue-router';

interface FastBracePermissionNode {
  code: string;
  name: string;
  route_path?: string | null;
  route_name?: string | null;
  component?: string | null;
  redirect?: string | null;
  icon?: string | null;
  sort_order?: number;
  is_hidden?: boolean;
  keep_alive?: boolean;
  meta?: Record<string, any> | null;
  children?: FastBracePermissionNode[];
  action?: FastBracePermissionNode[];
}

function toArcoMenus(nodes: FastBracePermissionNode[]): RouteRecordNormalized[] {
  return nodes.map((node) => ({
    path: node.route_path || `/${node.code.toLowerCase()}`,
    name: node.route_name || node.code,
    redirect: node.redirect || undefined,
    meta: {
      ...(node.meta || {}),
      locale: node.meta?.locale || node.name,
      icon: node.icon || undefined,
      order: node.sort_order ?? 0,
      requiresAuth: node.meta?.requiresAuth ?? true,
      hideInMenu: node.is_hidden ?? false,
      ignoreCache: !(node.keep_alive ?? true),
      roles: ['*'],
    },
    children: node.children?.length ? toArcoMenus(node.children) : [],
  })) as unknown as RouteRecordNormalized[];
}

export async function getMenuList() {
  const res = await axios.get<any, { code: number; data: FastBracePermissionNode[] }>(
    '/api/permissions/user/detailed',
  );
  return {
    ...res,
    data: toArcoMenus(res.data || []),
  };
}
```

### 4. Button-Level Permissions

Arco Pro's default `v-permission` directive checks role names. To support FastBrace's fine-grained action codes (e.g. `UserManage.Account:Add`), collect all `action[].code` values into `userStore.permissionCodes` and check against them in `src/directive/permission/index.ts`:

```vue
<a-button v-permission="['UserManage.Account:Add']" type="primary">
  Create Account
</a-button>
```

## Step 5: Feature Integration & Deployment

1. Add backend modules via [Skill](/en/advanced/engineering/skill), register route metadata in `infrastructure/utils/permission_constants.py`, and run `uv run python scripts/permission_init.py --force-recreate`;
1. Ensure matching route names exist under `src/router/routes/modules/`;
1. Deploy behind same-origin Nginx. See [Deployment Guide](/en/advanced/engineering/deployment-guide).

## Troubleshooting

### 1. Login fails or stays on the login page

Confirm `src/api/interceptor.ts` checks `res.code !== 200` (not `20000`) and reads the flat `res.access_token` field.

### 2. Sidebar is empty after enabling `menuFromServer: true`

Verify `GET /api/permissions/user/detailed` returns nodes and that each node's `name` matches a local route in `src/router/routes/modules/`.

### 3. Menu shows `menu.system.account` instead of readable labels

`meta.locale` is resolved by `vue-i18n`. If you do not define i18n keys for those items, map `locale` directly to `node.name`.

## Next Steps

- Backend permission design: [Permission System](/en/advanced/permission)
- Other frontend integrations: [Vben Admin](/en/practice/vben-admin), [Pure Admin](/en/practice/pure-admin), [shadcn-admin](/en/practice/shadcn-admin)
- AI-assisted development: [Skill](/en/advanced/engineering/skill), [MCP](/en/advanced/engineering/mcp)
