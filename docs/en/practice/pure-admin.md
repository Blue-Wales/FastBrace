# Integrating vue-pure-admin (Vue 3 + Element Plus)

If you prefer building admin dashboards with Vue 3 + Element Plus, you are likely familiar with [vue-pure-admin](https://github.com/pure-admin/vue-pure-admin) (and its minimal starter [pure-admin-thin](https://github.com/pure-admin/pure-admin-thin)) — a lightweight, ready-to-use admin frontend template with a built-in `v-auth` directive for button permissions.

This guide uses the everyday **User Account CRUD, Batch Status Toggle, and Button Permissions** flow as an example and walks you through the integration from scratch.

## Prerequisites

Before starting, make sure you have the following two things ready:

- **FastBrace backend running**: started locally at `http://127.0.0.1:8000` with the init scripts executed (default super-admin account: `admin`, password: `admin123456`; see [Getting Started](../intro/getting-started.md)).

- **Node.js 20+ and pnpm**: required for the frontend project.

______________________________________________________________________

## Step 1: Clone and Start pure-admin-thin

Start from the official minimal template `pure-admin-thin`, clone the repository, and start the dev server:

```bash
git clone https://github.com/pure-admin/pure-admin-thin.git
cd pure-admin-thin
pnpm install
pnpm dev
```

Open `http://localhost:8848` in your browser. Seeing the default login page confirms the frontend is running.

______________________________________________________________________

## Step 2: Connect Frontend and Backend

### 1. Update Development Environment Variables

Open `.env.development` in the project root, disable local mock data, and set the API prefix:

```dotenv
VITE_PORT = 8848
VITE_API_BASE_URL = /api
VITE_MOCK_ENABLE = false
```

### 2. Configure Vite Dev Proxy

Open `vite.config.ts` and add `server.proxy` to forward `/api` requests to the local FastBrace backend on port `8000`:

```ts
server: {
  port: VITE_PORT,
  host: "0.0.0.0",
  proxy: {
    "/api": {
      target: "http://127.0.0.1:8000",
      changeOrigin: true,
      rewrite: path => path.replace(/^\/api/, "")
    }
  }
}
```

### 3. Configure Axios Response Interceptor

Open `src/utils/http/index.ts`, point `baseURL` to `import.meta.env.VITE_API_BASE_URL || "/api"`, and unwrap FastBrace's response format in the response interceptor:

```ts
// Core logic inside the response interceptor
const payload = response.data;
if (payload?.code === 200) {
  return payload.data !== undefined ? payload.data : payload;
}
// Show backend error messages when code is not 200
const msg = payload?.error_message || payload?.message || "Request failed";
message(msg, { type: "error" });
return Promise.reject(new Error(msg));
```

> [!TIP]
> When filtering users by multiple roles, FastBrace expects query parameters formatted as `?role_ids=1&role_ids=2`. Adding `paramsSerializer: params => qs.stringify(params, { arrayFormat: "repeat", skipNulls: true })` to Axios handles this cleanly.

______________________________________________________________________

## Step 3: Implement User Account CRUD and Button Permissions

Next, call FastBrace's built-in endpoints directly:

| Feature                | FastBrace Endpoint               | Input / Output                                                   |
| :--------------------- | :------------------------------- | :--------------------------------------------------------------- |
| Paginated user list    | `GET /users`                     | Filter by name, mobile, roles, and status with pagination        |
| Get user detail        | `GET /users/{user_id}`           | Fetch complete user record to populate the edit dialog           |
| Create user            | `POST /users`                    | Send profile fields and role IDs to create a new account         |
| Update user            | `POST /users/{user_id}`          | Update name, mobile, roles, avatar, and other fields             |
| Delete user            | `DELETE /users/{user_id}`        | Delete a user account (super-admin is protected)                 |
| Batch enable / disable | `POST /users/batch/status`       | Send `{ user_id_list, status }`; disabling revokes active tokens |
| Reset user password    | `POST /users/{user_id}/password` | Update the login password for a specified user                   |
| Upload user avatar     | `POST /file/upload`              | Upload an image and submit returned metadata with the user form  |

Create `src/api/system/user.ts` with the following code:

```ts
import { http } from "@/utils/http";

// Paginated user list
export const getUserListApi = (params?: Record<string, any>) =>
  http.request("get", "/users", { params });

// User detail
export const getUserDetailApi = (userId: number | string) =>
  http.request("get", `/users/${userId}`);

// Create user
export const createUserApi = (data: Record<string, any>) =>
  http.request("post", "/users", { data });

// Update user
export const updateUserApi = (
  userId: number | string,
  data: Record<string, any>
) => http.request("post", `/users/${userId}`, { data });

// Delete user
export const deleteUserApi = (userId: number | string) =>
  http.request("delete", `/users/${userId}`);

// Batch enable / disable
export const batchUserStatusApi = (userIds: number[], status: boolean) =>
  http.request("post", "/users/batch/status", {
    data: { user_id_list: userIds, status }
  });
```

### Configure Button-Level Permissions

After login, attach FastBrace's action permission codes (such as `UserManage.Account:Add` and `UserManage.Account:ChangeStatus`) to each route's `meta.auths`, then use `v-auth` in your Vue template to control button visibility:

```html
<!-- Shown only when the role has Add permission -->
<el-button
  v-auth="'UserManage.Account:Add'"
  type="primary"
  @click="openCreateDialog"
>
  Add User
</el-button>

<!-- Shown only when the role has ChangeStatus permission -->
<el-button
  v-auth="'UserManage.Account:ChangeStatus'"
  @click="handleBatchStatus(false)"
>
  Batch Disable
</el-button>
```

### Verification Checklist

1. **Dynamic Menus and Route Mounting**
   After signing in with `admin` / `admin123456`, the frontend calls `GET /permissions/user/detailed`, converts the permission tree into dynamic routes, and renders **User Management → Accounts / Roles / Departments** in the sidebar.

1. **Multi-Filter Search and Pagination**
   Filtering by name, mobile, multiple roles, or status triggers `GET /api/users?page=1&page_size=10...` in the Network tab, and the returned `{ items, total }` payload directly updates the table and paginator.

1. **Create Form, Detail Hydration, and Avatar Upload**
   Selecting a local image first calls `POST /api/file/upload` to obtain `{ file_name, file_path }`, which is submitted with the form to `POST /api/users`; clicking **Edit** fetches the latest record via `GET /api/users/{user_id}` to populate the dialog.

1. **Batch Status Toggle and Button Permissions**
   Selecting regular users and clicking **Batch Disable** calls `POST /api/users/batch/status`, updating their status and revoking active tokens immediately; signing in with a role lacking codes like `UserManage.Account:Add` automatically hides those buttons via `v-auth`.

______________________________________________________________________

## FAQ

1. **Avatar upload returns 422 or missing file?**
   Do not hardcode `Content-Type: application/json` when sending `FormData`; remove that header so the browser sets `multipart/form-data` and its boundary automatically.

1. **Menus disappear after refreshing the page?**
   Check that `VITE_MOCK_ENABLE = false` in `.env.development` and that `getAsyncRoutes()` calls FastBrace's `GET /permissions/user/detailed`.

1. **Why can't the `admin` account be disabled or deleted?**
   FastBrace protects the super-admin account (`user_id = 1`) from being disabled or deleted. Click **Add User** to create a test account first when trying out those actions.

## Next Steps

Once the user management and button permission modules are in place, you can focus on building your business features:

- Want to see how React + shadcn/ui works with FastBrace for **login authentication and password change**? Continue with [Integrating shadcn-admin](./shadcn-admin.md).
- Want to see how Vue 3 + Ant Design Vue works with FastBrace for **role and permission tree configuration**? Continue with [Integrating vue-vben-admin](./vben-admin.md).
- If you like using AI-assisted coding, try FastBrace's built-in AI Skill to generate new module APIs and pages in the same style with a single prompt.
