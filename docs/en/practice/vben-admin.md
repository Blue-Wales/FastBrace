# Integrating vue-vben-admin (Vue 3 + Ant Design Vue)

If you build admin dashboards with Vue 3, you are likely familiar with [vue-vben-admin](https://github.com/vbenjs/vue-vben-admin) — a full-featured admin frontend template with built-in dynamic menus and access control.

This guide uses the core **Backend Dynamic Menus, Role Tree, and Permission Configuration** flow as an example and walks you through the integration from scratch.

## Prerequisites

Before starting, make sure you have the following two things ready:

- **FastBrace backend running**: started locally at `http://127.0.0.1:8000` with the init scripts executed (default super-admin account: `admin`, password: `admin123456`; see [Getting Started](../intro/getting-started.md)).

- **Node.js 20+ and pnpm**: Vben uses a monorepo layout and requires `pnpm` for installing dependencies.

______________________________________________________________________

## Step 1: Clone and Start vue-vben-admin

Using the Ant Design Vue app (`apps/web-antd`) as an example, clone the repository and start the dev server:

```bash
git clone https://github.com/vbenjs/vue-vben-admin.git
cd vue-vben-admin
pnpm install
pnpm dev:antd
```

Open `http://localhost:5555` in your browser. Seeing the default login page confirms the frontend is running.

______________________________________________________________________

## Step 2: Connect Frontend and Backend

### 1. Update Development Environment Variables

Open `apps/web-antd/.env.development`, disable the built-in mock server, and set the API prefix:

```dotenv
VITE_PORT=5555
VITE_GLOB_API_URL=/api
VITE_NITRO_MOCK=false
```

### 2. Configure Vite Dev Proxy

Open `apps/web-antd/vite.config.ts` and add `server.proxy` to forward `/api` requests to the local FastBrace backend on port `8000`:

```ts
export default defineConfig(async () => {
  return {
    vite: {
      server: {
        proxy: {
          '/api': {
            changeOrigin: true,
            rewrite: (path) => path.replace(/^\/api/, ''),
            target: 'http://127.0.0.1:8000',
            ws: true,
          },
        },
      },
    },
  };
});
```

### 3. Enable Backend Menus and Response Interceptor

Open `apps/web-antd/src/preferences.ts` and enable backend-driven menu mode:

```ts
export const overridesPreferences = defineOverridesPreferences({
  app: {
    accessMode: 'backend',
    defaultHomePath: '/dashboard',
    enableRefreshToken: true,
  },
});
```

Open `apps/web-antd/src/api/request.ts` and align the response interceptor with FastBrace's response format:

```ts
client.addResponseInterceptor(
  defaultResponseInterceptor({
    codeField: 'code',
    dataField: (res: any) => (res?.data !== undefined ? res.data : res),
    successCode: 200,
  }),
);
```

> [!TIP]
> Notice `res?.data !== undefined ? res.data : res`: FastBrace's standard business endpoints (such as `/role/tree`) place payloads inside `data`, while auth endpoints (such as `/login`) return `access_token` directly at the top level. This handles both response shapes cleanly.

______________________________________________________________________

## Step 3: Implement Dynamic Menus, Role Tree, and Permissions

Next, call FastBrace's built-in endpoints directly:

| Feature                     | FastBrace Endpoint                                                          | Input / Output                                                        |
| :-------------------------- | :-------------------------------------------------------------------------- | :-------------------------------------------------------------------- |
| Get current user menus      | `GET /permissions/user/detailed`                                            | Returns the menu tree with routes, icons, and action permission codes |
| Get role hierarchy tree     | `GET /role/tree?role_id=1`                                                  | Expands all roles starting from the super-admin root node             |
| Create / Edit / Delete role | `POST /role/add`, `POST /role/edit`, `DELETE /role/delete`                  | Manage role details and parent-child hierarchy                        |
| Get role permissions        | `GET /permissions/role/{role_id}`                                           | Returns the currently selected permission levels for each module      |
| Save role permissions       | `POST /permissions/role/save`                                               | Send `{ role_id, permissions }`; changes take effect immediately      |
| Manage role members         | `POST /role/user_list`, `POST /role/add_users`, `DELETE /role/delete_users` | Paginated member listing with batch assign and remove                 |

Create `apps/web-antd/src/api/system/role.ts` with the following code:

```ts
import { requestClient } from '#/api/request';

// Fetch the role hierarchy tree
export const getRoleTreeApi = (roleId = 1) =>
  requestClient.get('/role/tree', { params: { role_id: roleId } });

// Fetch permission configuration for a specific role
export const getRolePermissionTreeApi = (roleId: number) =>
  requestClient.get(`/permissions/role/${roleId}`);

// Save role permission configuration
export const saveRolePermissionsApi = (data: {
  role_id: number;
  permissions: Record<string, number[]>;
}) => requestClient.post('/permissions/role/save', data);

// Query role members (unregistered=true fetches users not yet bound to this role)
export const getRoleUserListApi = (data: {
  role_id: number;
  page?: number;
  page_size?: number;
  unregistered?: boolean;
}) => requestClient.post('/role/user_list', data);
```

### Live Integration Preview

#### 1. Backend-Driven Dynamic Menus After Login

After signing in with `admin` / `admin123456`, Vben automatically calls `GET /permissions/user/detailed`, renders the sidebar from FastBrace's menu tree (such as Dashboard, User Management → Accounts / Roles / Departments), and collects button-level permission codes.

![vue-vben-admin dynamic menu rendering](../../assets/vben-admin/01-dynamic-menu.png)

*Image path: `docs/assets/vben-admin/01-dynamic-menu.png` (replace the file with the same name to update).*

#### 2. Role Hierarchy Tree and Role Creation

Open **User Management → Roles**. The left panel displays the role hierarchy loaded from `GET /role/tree`. Click **Add Child Role** to create a new role (such as "Operations Specialist"), or edit and delete custom roles at any time.

![vue-vben-admin role hierarchy tree](../../assets/vben-admin/02-role-tree.png)

*Image path: `docs/assets/vben-admin/02-role-tree.png` (replace the file with the same name to update).*

#### 3. Configure and Save Role Permissions

Select any role on the left and open the **Permissions** tab to view its module permission switches (View, Operate, Manage). After adjusting selections, click **Save Permissions** (`POST /permissions/role/save`); users with that role see updated menus and actions on their next login.

![vue-vben-admin role permission assignment](../../assets/vben-admin/03-role-permissions.png)

*Image path: `docs/assets/vben-admin/03-role-permissions.png` (replace the file with the same name to update).*

#### 4. Assign or Remove Role Members

Switch to the **Members** tab to view all users bound to the selected role. Click **Add Members** to select from candidate users not yet assigned to this role and bind them in batch.

![vue-vben-admin role member management](../../assets/vben-admin/04-role-members.png)

*Image path: `docs/assets/vben-admin/04-role-members.png` (replace the file with the same name to update).*

______________________________________________________________________

## FAQ

1. **Login still hits mock data after updating the config?**
   Check that `VITE_NITRO_MOCK` in `apps/web-antd/.env.development` is set to `false`, and restart `pnpm dev:antd` after saving.

1. **Menus appear in the sidebar, but clicking one shows a blank page or 404?**
   Verify that the `component` path returned by FastBrace matches an actual `.vue` file under `apps/web-antd/src/views/` (for example, `/system/role/index` maps to `src/views/system/role/index.vue`).

1. **Why can't the super-admin role be deleted?**
   FastBrace protects the built-in super-admin role so you cannot accidentally lock yourself out. Create a regular child role first when testing updates and deletion.

## Next Steps

Once the core role and permission modules are in place, you can focus on building your business features:

- Want to see how React + shadcn/ui works with FastBrace for **login authentication and password change**? Continue with [Integrating shadcn-admin](./shadcn-admin.md).
- Want to see how Vue 3 + Element Plus works with FastBrace for **full user CRUD management**? Continue with [Integrating vue-pure-admin](./pure-admin.md).
- If you like using AI-assisted coding, try FastBrace's built-in AI Skill to generate new module APIs and pages in the same style with a single prompt.
