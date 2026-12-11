# Pure Admin Integration

FastBrace is designed as a **frontend-agnostic** backend framework. This guide explains how to integrate it with [vue-pure-admin](https://pure-admin.cn/pages/RBAC/) (Vue 3 + Element Plus + TypeScript + Vite), covering response protocol adaptation, JWT auth & token refresh, RBAC async routes (`getAsyncRoutes`), and button-level permissions (`meta.auths`).


## Prerequisites

| Dependency | Version                                          | Notes                        |
| ---------- | ------------------------------------------------ | ---------------------------- |
| Node.js    | 18+ (20+ recommended)                            | Pure Admin build environment |
| pnpm       | 9+                                               | Recommended package manager  |
| Backend    | See [Getting Started](/en/intro/getting-started) | MySQL / Redis / uv           |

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

Clone and run `pure-admin-thin` (or full `vue-pure-admin`):

```bash
git clone https://github.com/pure-admin/pure-admin-thin.git
cd pure-admin-thin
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

Pure Admin's mock APIs return `{ success: true, data: ... }`, whereas FastBrace uses numeric `code` responses:

| Endpoint Type                               | FastBrace Response Shape                                                  | Adaptation                                                   |
| ------------------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Standard business APIs                      | `{"code": 200, "message": "success", "data": ...}`                        | Treat `code === 200` as success in `src/utils/http/index.ts` |
| Auth endpoints (`/login`, `/refresh-token`) | Flat JSON: `{"code": 200, "access_token": "...", "refresh_token": "..."}` | Read `res.access_token` and `res.refresh_token` directly     |

Wrap login and refresh in `src/api/user.ts` to match Pure Admin's `setToken()` contract:

```ts
import { http } from '@/utils/http';

export interface FastBraceLoginResult {
  code: number;
  access_token: string;
  refresh_token: string;
}

export const getLogin = async (data: { username: string; password: string }) => {
  const res = await http.request<FastBraceLoginResult>('post', '/api/login', { data });
  return {
    success: res.code === 200,
    data: {
      username: data.username,
      roles: [],
      accessToken: res.access_token,
      refreshToken: res.refresh_token,
      expires: new Date(Date.now() + 2 * 60 * 60 * 1000),
    },
  };
};

export const refreshTokenApi = async (data: { refreshToken: string }) => {
  const res = await http.request<{ code: number; access_token: string; expires_in: number }>(
    'post',
    '/api/refresh-token',
    { data: { refresh_token: data.refreshToken } },
  );
  return {
    success: res.code === 200,
    data: {
      accessToken: res.access_token,
      refreshToken: data.refreshToken,
      expires: new Date(Date.now() + (res.expires_in || 7200) * 1000),
    },
  };
};
```

## Step 3: Auth Headers & Logout

1. **Bearer Token**: Pure Admin's `formatToken(data.accessToken)` already sends `Authorization: Bearer <accessToken>`, matching FastBrace out of the box;
1. **Profile & Role**: Call `GET /api/current-role` and `GET /api/users/me` after login to populate `userStore`;
1. **Logout**: Call `POST /api/logout` with `{"refresh_token": "..."}` inside `userStore.logOut()`;
1. **Optional RSA**: If backend RSA is enabled, fetch `GET /api/security/public-key` before calling `POST /api/login` (see [Encryption](/en/advanced/encryption)).

## Step 4: RBAC Async Routes & Button Permissions

Per the [Pure Admin RBAC Documentation](https://pure-admin.cn/pages/RBAC/), Pure Admin loads dynamic routes via `getAsyncRoutes` and controls button visibility via `meta.auths`.

### 1. Field Mapping

| FastBrace Field | Pure Admin Field | Description                                                                        |
| --------------- | ---------------- | ---------------------------------------------------------------------------------- |
| `route_path`    | `path`           | Route path (e.g. `/system/account`)                                                |
| `route_name`    | `name`           | Unique route name (must match `defineOptions({ name })` in the `.vue` component)   |
| `component`     | `component`      | Omit when `LAYOUT`; strip leading `/` for leaf pages (e.g. `system/account/index`) |
| `redirect`      | `redirect`       | Directory redirect path                                                            |
| `name`          | `meta.title`     | Menu title                                                                         |
| `icon`          | `meta.icon`      | Iconify icon (supported natively by Pure Admin)                                    |
| `sort_order`    | `meta.rank`      | Root menu sort weight (ascending)                                                  |
| `is_hidden`     | `meta.showLink`  | Inverted: `!is_hidden`                                                             |
| `keep_alive`    | `meta.keepAlive` | Enable page caching                                                                |
| `action[].code` | `meta.auths`     | Button permission codes for that page, e.g. `["UserManage.Account:Add"]`           |
| `children`      | `children`       | Nested child routes                                                                |

### 2. `getAsyncRoutes` Adapter

Update `src/api/routes.ts`:

```ts
import { http } from '@/utils/http';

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

function toPureRoutes(nodes: FastBracePermissionNode[], isRoot = true): any[] {
  return nodes.map((node) => {
    const isLayout = node.component === 'LAYOUT';
    const auths = (node.action || []).map((act) => act.code);

    const route: Record<string, any> = {
      path: node.route_path || `/${node.code.toLowerCase()}`,
      name: node.route_name || node.code,
      redirect: node.redirect || undefined,
      meta: {
        ...(node.meta || {}),
        title: node.name,
        icon: node.icon || undefined,
        showLink: !(node.is_hidden ?? false),
        keepAlive: node.keep_alive ?? true,
        ...(isRoot ? { rank: node.sort_order ?? 0 } : {}),
        ...(auths.length ? { auths } : {}),
      },
    };

    if (!isLayout && node.component) {
      route.component = node.component.replace(/^\//, '');
    }

    if (node.children?.length) {
      route.children = toPureRoutes(node.children, false);
    }

    return route;
  });
}

export const getAsyncRoutes = async () => {
  const res = await http.request<{ code: number; data: FastBracePermissionNode[] }>(
    'get',
    '/api/permissions/user/detailed',
  );
  return {
    success: res.code === 200,
    data: toPureRoutes(res.data || []),
  };
};
```

### 3. Button-Level Permissions

```vue
<template>
  <!-- 1. Directive -->
  <el-button v-auth="'UserManage.Account:Add'">Create Account</el-button>

  <!-- 2. Component -->
  <Auth value="UserManage.Account:Delete">
    <el-button type="danger">Delete Account</el-button>
  </Auth>

  <!-- 3. Helper function -->
  <el-button v-if="hasAuth('UserManage.Account:Edit')">Edit Account</el-button>
</template>

<script setup lang="ts">
import { hasAuth } from '@/router/utils';
</script>
```

## Step 5: Feature Integration & Deployment

1. Add new backend modules using [Skill](/en/advanced/engineering/skill), update `infrastructure/utils/permission_constants.py`, and run `uv run python scripts/permission_init.py --force-recreate`;
1. Create matching `.vue` views under `src/views/`;
1. Deploy behind same-origin Nginx (frontend `dist/` + `/api/` proxied to FastBrace). See [Deployment Guide](/en/advanced/engineering/deployment-guide).

## Troubleshooting

### 1. KeepAlive does not cache pages

Verify `route_name` matches `defineOptions({ name: '...' })` inside your `.vue` component and `keep_alive` is `true`.

### 2. Dynamic routes disappear or 404 on page refresh

Confirm `getAsyncRoutes` returns `{ success: true, data: [...] }` and `initRouter()` runs cleanly without interceptor errors.

### 3. `v-auth` does not hide or show buttons

Pure Admin reads `meta.auths` from the active leaf route. Ensure the adapter attaches `node.action[].code` to the leaf route's `meta.auths`.

## Next Steps

- Backend permission design: [Permission System](/en/advanced/permission)
- Other frontend integrations: [Vben Admin](/en/practice/vben-admin), [Arco Design Pro](/en/practice/arco-admin), [shadcn-admin](/en/practice/shadcn-admin)
- AI-assisted development: [Skill](/en/advanced/engineering/skill), [MCP](/en/advanced/engineering/mcp)
