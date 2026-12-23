# 对接 shadcn-admin（React）

如果你熟悉用 React 写后台管理系统，那么应该了解过 [shadcn-admin](https://github.com/satnaing/shadcn-admin) ， 一款清爽、现代、颜值很高的中后台前端框架

这篇指南会以最核心的 **「登录认证、文件上传与修改密码」** 为例，带你从零跑通整套流程。

## 前置准备

开始前，确认你手头已经准备好两样东西：

- **FastBrace 后端已启动**：本地运行在 `http://127.0.0.1:8000`，并且跑过初始化脚本（默认超级管理员账号是 `admin`，密码 `admin123456`，具体可看 [快速开始](../intro/getting-started.md)）。

- **Node.js 20+ 与 pnpm**：前端工程需要用到。

______________________________________________________________________

## 第一步：拉取并启动 shadcn-admin

先从 GitHub 把模板拉下来，装好依赖并启动：

```bash
git clone https://github.com/satnaing/shadcn-admin.git
cd shadcn-admin
pnpm install
pnpm dev
```

浏览器打开 `http://localhost:5173`，能看到默认的登录页面就说明前端跑起来了。

______________________________________________________________________

## 第二步：打通前后端

### 1. 新建环境变量文件

在项目根目录新建 `.env.development`：

```dotenv
VITE_API_BASE_URL=/api
VITE_API_TIMEOUT=15000
```

### 2. 配置 Vite 开发代理

打开 `vite.config.ts`，加一段 `server.proxy`，把前端发往 `/api` 和 `/uploads` 的请求自动转发到本机 8000 端口的 FastBrace：

```ts
export default defineConfig({
  // ...保留原有 plugins 与 resolve 配置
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

### 3. 封装 Axios 请求实例

创建 `src/lib/api-client.ts` 文件，并在 `src/lib/api-client.ts` 里复制如下代码：

```ts
import axios, { AxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth-store'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
})

// 1. 每次发请求前，自动带上登录拿到的 Token（上传 FormData 时交由浏览器自动设置 Content-Type）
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

// 2. 收到响应后，把 FastBrace 的外层壳拆开，直接把数据交给你
apiClient.interceptors.response.use((response) => {
  const res = response.data
  if (res?.code === 200) {
    return res.data !== undefined ? res.data : res
  }
  // Token 过期时自动用 refresh_token 续期（完整版可参考源码）
  const msg = res?.error_message || res?.message || '请求失败'
  return Promise.reject(new AxiosError(msg, String(res?.code ?? '')))
})
```

> [!TIP]
> 注意这里 `res.data !== undefined ? res.data : res` ，FastBrace 的普通业务接口（如 `/users`、`/file/upload`）把内容放在 `data` 里，而登录接口（如 `/login`）是直接平铺返回 `access_token` 的，这样写两类接口都能顺畅兼容。

______________________________________________________________________

## 第三步：跑通登录、文件上传与修改密码

接下来我们直接调用 FastBrace 现成的接口：

| 功能清单           | FastBrace 接口            | 入参 / 返回                                                             |
| :----------------- | :------------------------ | :---------------------------------------------------------------------- |
| 账号密码登录       | `POST /login`             | 传 `{ username, password }`，获取 `access_token` 和 `refresh_token`     |
| 获取当前用户信息   | `GET /users/me`           | 拿到昵称、头像、你拥有的所有角色列表                                    |
| 上传文件 / 头像    | `POST /file/upload`       | 传 `FormData`（`file` 与 `file_type`），返回 `{ file_name, file_path }` |
| 更新个人资料与头像 | `POST /users/me`          | 传 `{ nick_name, personal_avatar }`，持久化新头像与昵称                 |
| 修改自己的密码     | `POST /users/me/password` | 传旧密码与新密码，改完后旧登录态自动失效                                |
| 安全退出登录       | `POST /logout`            | 传 `{ refresh_token }`，让后端彻底作废令牌                              |

创建 `src/lib/fastbrace-file.ts` 与 `src/lib/fastbrace-auth.ts`，完善如下核心代码：

```ts
import { apiClient } from '@/lib/api-client'
import { useAuthStore } from '@/stores/auth-store'

// 1. 登录并把两个 Token 存起来
export async function loginWithFastBrace(username: string, password: string) {
  const res = await apiClient.post('/login', { username, password })
  const { auth } = useAuthStore.getState()
  auth.setAccessToken(res.access_token)
  auth.setRefreshToken(res.refresh_token)
  return apiClient.get('/users/me')
}

// 2. 上传文件（支持 personal_avatar / personal_photo / personal_qr_code / markdown_file）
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

// 3. 修改当前用户密码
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

### 实际联调效果

#### 1. 真实账号登录

访问 `/sign-in`，输入默认管理员账号 `admin` 和密码 `admin123456`。点击登录后，可以在浏览器开发者工具的 Network 面板看到 `POST /api/login` 返回 `code: 200`。

![shadcn-admin 登录页对接 FastBrace](../../assets/cn/shadcn-admin/01-login.png)

#### 2. 头像与通用文件上传

进入「设置 → 个人资料」页面，上传新头像后点击「保存个人资料」（调用 `POST /file/upload` 与 `POST /users/me`），右上角与侧边栏头像会实时刷新；下方通用上传面板还支持切换 4 种 `file_type` 拖拽上传文件、查看进度并直接预览或复制链接。

![shadcn-admin 个人资料与文件上传](../../assets/cn/shadcn-admin/02-dashboard-menu.png)

#### 3. 修改当前密码并自动重新登录

进入「设置 → 账户安全」页面，输入旧密码与新密码并提交。FastBrace 修改成功后会自动吊销旧令牌，前端清空本地登录状态并跳回登录页，使用新密码即可重新进入系统。

![shadcn-admin 账户设置与修改密码](../../assets/cn/shadcn-admin/04-change-password.png)

______________________________________________________________________

## 常见问题

1. **登录接口报 404 或跨域错误？**
   检查一下 `vite.config.ts` 的 `server.proxy` 有没有写对，以及 FastBrace 后端是不是真的运行在 `8000` 端口。改完 `vite.config.ts` 或 `.env.development` 后记得重启 `pnpm dev`。

1. **上传文件时报 422 或提示文件类型不在规定范围内？**
   确认发送 `FormData` 时没有手动写死 `Content-Type: application/json`，并且传入的 `file_type` 属于 FastBrace 的 `FileType` 枚举值（`personal_avatar`、`personal_photo`、`personal_qr_code`、`markdown_file`）。

1. **点击退出登录后，旧 Token 还能用吗？**
   不能。只要退出时调用了 `POST /logout` 并传入 `refresh_token`，FastBrace 会在服务端直接吊销会话。

## 下一步

认证与文件上传基础模块完成后，后续就可以认真打磨业务功能了：

- 想看看 Vue 3 + Ant Design Vue 怎么配合 FastBrace 做**角色和权限树配置**？接着看 [对接 vue-vben-admin](./vben-admin.md)。
- 想看看 Vue 3 + Element Plus 怎么配合 FastBrace 做**完整的用户增删改查**？接着看 [对接 vue-pure-admin](./pure-admin.md)。
- 如果你习惯用 AI 辅助写代码，别忘了试试 FastBrace 内置的 AI Skill，一句话就能按同样风格帮你生成新模块接口和页面！
