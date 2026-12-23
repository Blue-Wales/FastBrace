# Integrating shadcn-admin (React)

If you build admin dashboards with React, you are likely familiar with [shadcn-admin](https://github.com/satnaing/shadcn-admin) — a clean, modern, and well-crafted admin frontend template.

This guide uses the core **Login Authentication, File Upload, and Password Change** flow as an example and walks you through the integration from scratch.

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

Open `vite.config.ts` and add `server.proxy` to forward `/api` and `/uploads` requests to the local FastBrace backend on port `8000`:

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
      '/uploads': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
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

// 1. Attach the Bearer token automatically before every request (let the browser set Content-Type for FormData)
apiClient.interceptors.request.use((config) => {
  if (config.data instanceof FormData) {
    delete config.headers['Content-Type']
  }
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
> Notice `res.data !== undefined ? res.data : res`: FastBrace's standard business endpoints (such as `/users` and `/file/upload`) place payloads inside `data`, while auth endpoints (such as `/login`) return `access_token` directly at the top level. This handles both response shapes cleanly.

______________________________________________________________________

## Step 3: Implement Login, File Upload, and Password Change

Next, call FastBrace's built-in endpoints directly:

| Feature                   | FastBrace Endpoint        | Input / Output                                                               |
| :------------------------ | :------------------------ | :--------------------------------------------------------------------------- |
| Username & password login | `POST /login`             | Send `{ username, password }`, receive `access_token` and `refresh_token`    |
| Get current user profile  | `GET /users/me`           | Receive nickname, avatar, and all roles assigned to the user                 |
| Upload file / avatar      | `POST /file/upload`       | Send `FormData` (`file` and `file_type`), receive `{ file_name, file_path }` |
| Update profile & avatar   | `POST /users/me`          | Send `{ nick_name, personal_avatar }` to persist the new avatar and nickname |
| Change own password       | `POST /users/me/password` | Send old and new passwords; old sessions are invalidated automatically       |
| Sign out securely         | `POST /logout`            | Send `{ refresh_token }` so the backend revokes the token                    |

Create `src/lib/fastbrace-file.ts` and `src/lib/fastbrace-auth.ts` with the following core code:

```ts
import { apiClient } from '@/lib/api-client'
import { useAuthStore } from '@/stores/auth-store'

// 1. Sign in and store both tokens
export async function loginWithFastBrace(username: string, password: string) {
  const res = await apiClient.post('/login', { username, password })
  const { auth } = useAuthStore.getState()
  auth.setAccessToken(res.access_token)
  auth.setRefreshToken(res.refresh_token)
  return apiClient.get('/users/me')
}

// 2. Upload a file (supports personal_avatar / personal_photo / personal_qr_code / markdown_file)
export async function uploadFileToFastBrace(
  file: File,
  fileType = 'personal_avatar',
  onProgress?: (percent: number) => void
) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('file_type', fileType)

  return apiClient.post('/file/upload', formData, {
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded * 100) / event.total))
      }
    },
  })
}

// 3. Change the current user's password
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

![shadcn-admin sign-in connected to FastBrace](../../assets/en/shadcn-admin/01-login.png)

#### 2. Avatar and File Upload

Open **Settings → Profile**, upload a new avatar image, and click **Save Profile** (`POST /file/upload` + `POST /users/me`) to update the header and sidebar avatar immediately. The general upload panel below also supports switching between all 4 `file_type` options, drag-and-drop uploading with progress tracking, live previews, and one-click URL copy.

![shadcn-admin profile and file upload](../../assets/en/shadcn-admin/02-dashboard-menu.png)

#### 3. Change Current Password and Auto Re-Login

Go to **Settings → Account**, enter your current and new passwords, and submit. FastBrace revokes the old token upon success, the frontend clears local session state and redirects back to `/sign-in`, and you can log in again with the new password.

![shadcn-admin account settings and password change](../../assets/en/shadcn-admin/04-change-password.png)

______________________________________________________________________

## FAQ

1. **Getting 404 or CORS errors on the login endpoint?**
   Check that `server.proxy` in `vite.config.ts` is configured correctly and that the FastBrace backend is running on port `8000`. Remember to restart `pnpm dev` after modifying `vite.config.ts` or `.env.development`.

1. **File upload returns 422 or says the file type is not allowed?**
   Make sure you do not force `Content-Type: application/json` when sending `FormData`, and verify that `file_type` matches one of FastBrace's `FileType` enum members (`personal_avatar`, `personal_photo`, `personal_qr_code`, `markdown_file`).

1. **Can the old token still be used after signing out?**
   No. As long as `POST /logout` is called with `refresh_token`, FastBrace revokes the session on the server side.

## Next Steps

Once the core authentication and file upload modules are in place, you can focus on building your business features:

- Want to see how Vue 3 + Ant Design Vue works with FastBrace for **role and permission tree configuration**? Continue with [Integrating vue-vben-admin](./vben-admin.md).
- Want to see how Vue 3 + Element Plus works with FastBrace for **full user CRUD management**? Continue with [Integrating vue-pure-admin](./pure-admin.md).
- If you like using AI-assisted coding, try FastBrace's built-in AI Skill to generate new module APIs and pages in the same style with a single prompt.
