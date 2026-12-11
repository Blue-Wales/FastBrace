# Vben Admin Integration

FastBrace is designed as a **frontend-agnostic** backend framework. This guide walks through integrating it with [Vben Admin v5](https://doc.vben.pro/guide/in-depth/access.html) (Vue 3 + TypeScript + Vite), covering response protocol adaptation, JWT login, optional RSA password encryption, backend-driven dynamic menus, button-level permissions, and production deployment.



Frontend and backend are completely decoupled: use the Vite dev proxy during local development and Nginx reverse proxy in production to avoid CORS issues.

## Prerequisites

| Dependency | Version                                          | Notes                               |
| ---------- | ------------------------------------------------ | ----------------------------------- |
| Node.js    | 20+                                              | Build environment for Vben Admin v5 |
| pnpm       | 9+                                               | Recommended package manager         |
| Backend    | See [Getting Started](/en/intro/getting-started) | MySQL / Redis / uv                  |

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

> By default FastBrace enables `allow_origins=["*"]` for smooth local development. Restrict allowed origins or route through same-origin Nginx in production.

## Step 2: Configure Vite Proxy & Response Adapter

Clone and start Vben Admin v5:

```bash
git clone https://github.com/vbenjs/vue-vben-admin.git
cd vue-vben-admin
pnpm install
pnpm dev:antd
```

Configure the proxy in your target app directory (e.g. `apps/web-antd/`):

```ini
# apps/web-antd/.env.development
VITE_GLOB_API_URL=/api
```

```ts
// vite.config.mts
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

Vben Admin expects `{ code: 0, data, message }` by default, whereas FastBrace returns:

| Endpoint Type                                               | FastBrace Response Shape                                                  | Adaptation                                                                 |
| ----------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Standard business APIs (`/permissions/**`, `/users/**`)     | `{"code": 200, "message": "success", "data": ...}`                        | Treat `code === 200` as success and unwrap `data`                          |
| Auth endpoints (`/login`, `/refresh-token`, `/switch-role`) | Flat JSON: `{"code": 200, "access_token": "...", "refresh_token": "..."}` | No outer `data` wrapper; return payload directly when `data === undefined` |

Update `src/api/request.ts` in Vben:

```ts
client.addResponseInterceptor({
  fulfilled: (response) => {
    const payload = response.data;
    if (payload && payload.code === 200) {
      return payload.data !== undefined ? payload.data : payload;
    }
    throw Object.assign(new Error(payload?.message || 'Request failed'), { response });
  },
});
```

## Step 3: Integrate Login & Auth

FastBrace authentication endpoints accept **JSON request bodies**:

```text
POST /login        Content-Type: application/json
{
  "username": "admin",
  "password": "admin123456",   // Plaintext or RSA-encrypted ciphertext
  "role_id": null              // Optional: choose role for multi-role users
}

Response:
{
  "code": 200,
  "access_token": "...",
  "refresh_token": "..."
}
```

Key integration points:

1. **Login**: Send JSON to `POST /login` and store `access_token` and `refresh_token` in Vben's Auth Store;
1. **Bearer Token**: Attach `Authorization: Bearer <access_token>` to subsequent requests;
1. **Token Refresh**: Call `POST /refresh-token` with `{"refresh_token": "..."}` when the access token expires;
1. **Logout**: Call `POST /logout` (with Bearer token and JSON body `{"refresh_token": "..."}`) to revoke the refresh token;
1. **Role Switching**: Call `POST /switch-role` with `{"role_id": 2}` to support multi-role switching.

### Optional: RSA Password Encryption

When `rsa.enabled` is turned on in the backend (see [Encryption](/en/advanced/encryption)):

```text
1. GET /security/public-key   →  Fetch public_key and fingerprint
2. Encrypt password on the client with RSA-OAEP-SHA256
3. POST /login with the ciphertext
```

## Step 4: Dynamic Menus & Permissions

Per the [Vben Admin Access Control Guide](https://doc.vben.pro/guide/in-depth/access.html), Vben v5 supports `frontend`, `backend`, and `mixed` access modes. We recommend **`backend` mode** so FastBrace serves both dynamic menus and button-level access codes.

### 1. Enable Backend Access Mode

In `src/preferences.ts`:

```ts
import { defineOverridesPreferences } from '@vben/preferences';

export const overridesPreferences = defineOverridesPreferences({
  app: {
    accessMode: 'backend',
  },
});
```

### 2. Field Mapping

`GET /permissions/user/detailed` returns the permission tree filtered for the current user, complete with frontend route and menu metadata:

| FastBrace Field | Vben Admin v5 Field | Description                                                              |
| --------------- | ------------------- | ------------------------------------------------------------------------ |
| `route_path`    | `path`              | Route path (e.g. `/system/account`)                                      |
| `route_name`    | `name`              | Globally unique route name (used by Tabs & KeepAlive)                    |
| `component`     | `component`         | Map `LAYOUT` to `BasicLayout`; business pages map to view paths          |
| `redirect`      | `redirect`          | Default redirect path for directory routes                               |
| `name`          | `meta.title`        | Menu title (or use `meta.locale` for i18n)                               |
| `icon`          | `meta.icon`         | Iconify icon name (e.g. `lucide:users`)                                  |
| `sort_order`    | `meta.order`        | Menu sort order (ascending)                                              |
| `is_hidden`     | `meta.hideInMenu`   | Hide item in sidebar menu                                                |
| `keep_alive`    | `meta.keepAlive`    | Enable page caching                                                      |
| `meta`          | Extra `meta` fields | Pass through `activeMenu`, `iframeSrc`, `menuVisibleWithForbidden`, etc. |
| `children`      | `children`          | Nested submenu modules                                                   |
| `action[].code` | `accessCodes`       | Button-level permission codes, e.g. `UserManage.Account:Add`             |

### 3. Adapter Example

In `src/router/access.ts`, transform FastBrace's tree into Vben routes and collect button-level access codes:

```ts
import type { RouteRecordStringComponent } from '@vben/types';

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

export function transformToVbenMenus(
  nodes: FastBracePermissionNode[],
): RouteRecordStringComponent[] {
  return nodes.map((node) => ({
    path: node.route_path || `/${node.code.toLowerCase()}`,
    name: node.route_name || node.code,
    component: node.component === 'LAYOUT' ? 'BasicLayout' : node.component || '',
    redirect: node.redirect || undefined,
    meta: {
      ...(node.meta || {}),
      title: node.name,
      icon: node.icon || undefined,
      order: node.sort_order ?? 0,
      hideInMenu: node.is_hidden ?? false,
      keepAlive: node.keep_alive ?? true,
    },
    children: node.children?.length ? transformToVbenMenus(node.children) : undefined,
  }));
}

export function extractVbenAccessCodes(nodes: FastBracePermissionNode[]): string[] {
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

### 4. Button-Level Permissions

Store the extracted codes via `accessStore.setAccessCodes(codes)` and use Vben's built-in directive or component:

```vue
<template>
  <!-- Directive -->
  <Button v-access:code="'UserManage.Account:Add'">Create Account</Button>

  <!-- Component -->
  <AccessControl :codes="['UserManage.Account:Delete']" type="code">
    <Button danger>Delete Account</Button>
  </AccessControl>
</template>
```

## Step 5: Feature Integration & Deployment

1. Add backend modules following the [API Layer Guide](/en/advanced/architecture/api-layer) or [Skill](/en/advanced/engineering/skill), register `route_path` / `component` in `infrastructure/utils/permission_constants.py`, and run `uv run python scripts/permission_init.py --force-recreate`;
1. Create matching views under Vben's `src/views/` directory;
1. In production, serve static assets and proxy `/api/` to FastBrace via Nginx:

```nginx
server {
    listen 80;
    server_name admin.example.com;

    location / {
        root /var/www/vben-dist;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

See [Deployment Guide](/en/advanced/engineering/deployment-guide) and [CI/CD Pipeline](/en/advanced/engineering/cicd-pipeline) for containerized backend delivery.

## Troubleshooting

### 1. Login succeeds but `access_token` is `undefined`

`/login` returns a flat JSON object (`{"code": 200, "access_token": "...", "refresh_token": "..."}`) without a `data` wrapper. Ensure your response interceptor falls back to the raw payload when `payload.data === undefined`.

### 2. Requests return 401

Verify the `Authorization: Bearer <access_token>` header is attached, refresh expired tokens via `POST /refresh-token`, and confirm the Vite `/api` proxy is active.

### 3. Dynamic route loads as a blank page

Ensure `component` paths in `permission_constants.py` match files in Vben's `src/views/` and that top-level `LAYOUT` nodes are mapped to `BasicLayout`.

## Next Steps

- Backend permission design: [Permission System](/en/advanced/permission)
- Other frontend integrations: [Pure Admin](/en/practice/pure-admin), [Arco Design Pro](/en/practice/arco-admin), [shadcn-admin](/en/practice/shadcn-admin)
- AI-assisted development: [Skill](/en/advanced/engineering/skill), [MCP](/en/advanced/engineering/mcp)
