# Integrating shadcn-admin (React)

If you build admin dashboards with React, you are likely familiar with [shadcn-admin](https://github.com/satnaing/shadcn-admin) — a clean, modern, and well-crafted admin frontend template.

This guide uses the core **Login Authentication, Role Switching, and Password Change** flow as an example and walks you through the integration from scratch.

## Prerequisites

Before starting, make sure you have the following two things ready:

- **FastBrace backend running**: started locally at `http://127.0.0.1:8000` with the init scripts executed (default super-admin account: `admin`, password: `admin123456`; see [Getting Started](../intro/getting-started.md)).

- **Node.js 20+ and pnpm**: required for the frontend project.

______________________________________________________________________

## Step 1: Clone and Start shadcn-admin

Clone the template from GitHub, install dependencies, and start the dev server:

```bash
git clone https://github.com/satnaing/shadcn-admin.git
cd shadcn-admin
pnpm install
pnpm dev
```

Open `http://localhost:5173` in your browser. Seeing the default sign-in page confirms the frontend is running.

______________________________________________________________________

## Step 2: Connect Frontend and Backend

### 1. Create Environment Variables File

Create `.env.development` in the project root:

```dotenv
VITE_API_BASE_URL=/api
VITE_API_TIMEOUT=15000
```

### 2. Configure Vite Dev Proxy

Open `vite.config.ts` and add `server.proxy` to forward `/api` requests to the local FastBrace backend on port `8000`:

```ts
export default defineConfig({
  // ...keep existing plugins and resolve config
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
```

### 3. Configure an Axios Request Instance

Create `src/lib/api-client.ts` and copy the following code into it:

```ts
import axios, { AxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth-store'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
})

// 1. Attach the Bearer token automatically before every request
apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().auth.accessToken
  if (token && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 2. Unwrap FastBrace's response envelope and return data directly
apiClient.interceptors.response.use((response) => {
  const res = response.data
  if (res?.code === 200) {
    return res.data !== undefined ? res.data : res
  }
  // Renew automatically via refresh_token when expired (see full source)
  const msg = res?.error_message || res?.message || 'Request failed'
  return Promise.reject(new AxiosError(msg, String(res?.code ?? '')))
})
```

> [!TIP]
> Notice `res.data !== undefined ? res.data : res`: FastBrace's standard business endpoints (such as `/users`) place payloads inside `data`, while auth endpoints (such as `/login`) return `access_token` directly at the top level. This handles both response shapes cleanly.

______________________________________________________________________

## Step 3: Implement Login, Role Switching, and Password Change

Next, call FastBrace's built-in endpoints directly:

| Feature                   | FastBrace Endpoint               | Input / Output                                                            |
| :------------------------ | :------------------------------- | :------------------------------------------------------------------------ |
| Username & password login | `POST /login`                    | Send `{ username, password }`, receive `access_token` and `refresh_token` |
| Get current user profile  | `GET /users/me`                  | Receive nickname, avatar, and all roles assigned to the user              |
| Get active role           | `GET /current-role`              | Receive the currently active role name and ID                             |
| Get menus & permissions   | `GET /permissions/user/detailed` | Receive the menu tree and button permissions visible to the active role   |
| Switch active role        | `POST /switch-role`              | Send `{ role_id }`, receive a new `access_token` for that role            |
| Change own password       | `POST /users/me/password`        | Send old and new passwords; old sessions are invalidated automatically    |
| Sign out securely         | `POST /logout`                   | Send `{ refresh_token }` so the backend revokes the token                 |

Create `src/lib/fastbrace-auth.ts` with the following code:

```ts
import { apiClient } from '@/lib/api-client'
import { useAuthStore } from '@/stores/auth-store'

// Sign in and store both tokens
export async function loginWithFastBrace(username: string, password: string) {
  const res = await apiClient.post('/login', { username, password })
  const { auth } = useAuthStore.getState()
  auth.setAccessToken(res.access_token)
  auth.setRefreshToken(res.refresh_token)

  // Fetch user profile, active role, and menu permissions
  const [user, currentRole, permissions] = await Promise.all([
    apiClient.get('/users/me'),
    apiClient.get('/current-role'),
    apiClient.get('/permissions/user/detailed'),
  ])
  return { user, currentRole, permissions }
}

// Switch role: store the new token and refresh menus
export async function switchUserRole(roleId: number) {
  const res = await apiClient.post('/switch-role', { role_id: roleId })
  useAuthStore.getState().auth.setAccessToken(res.access_token)
}

// Change the current user's password
export async function changeMyPassword(
  oldPassword: string,
  newPassword: string,
  confirmPassword: string
) {
  return apiClient.post('/users/me/password', {
    old_password: oldPassword,
    password: newPassword,
    password_confirm: confirmPassword,
  })
}
```

### Live Integration Preview

#### 1. Real Account Sign-In

Visit `/sign-in` and enter the default admin account `admin` with password `admin123456`. After submitting, you can see `POST /api/login` return `code: 200` in the browser Network tab.

![shadcn-admin sign-in connected to FastBrace](../../assets/shadcn-admin/01-login.png)

#### 2. Dynamic Sidebar Driven by Backend Permissions

After signing in, you are redirected to the dashboard. The left sidebar is no longer hardcoded mock data — it is rendered dynamically from FastBrace's `/permissions/user/detailed`, and the bottom-left area displays the current user's real nickname and role.

![shadcn-admin dashboard and dynamic sidebar](../../assets/shadcn-admin/02-dashboard-menu.png)

#### 3. Change Current Password and Auto Re-Login

Go to **Settings → Account**, enter your current and new passwords, and submit. FastBrace revokes the old token upon success, the frontend clears local session state and redirects back to `/sign-in`, and you can log in again with the new password.

![shadcn-admin account settings and password change](../../assets/shadcn-admin/04-change-password.png)

______________________________________________________________________

## FAQ

1. **Getting 404 or CORS errors on the login endpoint?**
   Check that `server.proxy` in `vite.config.ts` is configured correctly and that the FastBrace backend is running on port `8000`. Remember to restart `pnpm dev` after modifying `vite.config.ts` or `.env.development`.

1. **Login succeeded, but the left sidebar is empty?**
   Most likely the permission initialization script has not been run yet. Go to the FastBrace root directory and run `python scripts/permission_init.py`.

1. **Can the old token still be used after signing out?**
   No. As long as `POST /logout` is called with `refresh_token`, FastBrace revokes the session on the server side.

## Next Steps

Once the core authentication and permission modules are in place, you can focus on building your business features:

- Want to see how Vue 3 + Ant Design Vue works with FastBrace for **role and permission tree configuration**? Continue with [Integrating vue-vben-admin](./vben-admin.md).
- Want to see how Vue 3 + Element Plus works with FastBrace for **full user CRUD management**? Continue with [Integrating vue-pure-admin](./pure-admin.md).
- If you like using AI-assisted coding, try FastBrace's built-in AI Skill to generate new module APIs and pages in the same style with a single prompt.
