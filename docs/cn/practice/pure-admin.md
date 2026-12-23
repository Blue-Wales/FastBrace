# 对接 vue-pure-admin（Vue 3 + Element Plus）

如果你习惯使用 Vue 3 + Element Plus 开发中后台系统，那么应该了解过 [vue-pure-admin](https://github.com/pure-admin/vue-pure-admin)（以及官方精简版 [pure-admin-thin](https://github.com/pure-admin/pure-admin-thin)），一款轻量、开箱即用且内置 `v-auth` 按钮权限指令的中后台前端框架。

这篇指南会以日常开发最常用的 **「用户账户增删改查、批量启停与按钮权限」** 为例，带你从零跑通整套流程。

## 前置准备

开始前，确认你手头已经准备好两样东西：

- **FastBrace 后端已启动**：本地运行在 `http://127.0.0.1:8000`，并且跑过初始化脚本（默认超级管理员账号是 `admin`，密码 `admin123456`，具体可看 [快速开始](../intro/getting-started.md)）。

- **Node.js 20+ 与 pnpm**：前端工程需要用到。

______________________________________________________________________

## 第一步：拉取并启动 pure-admin-thin

推荐从官方精简版 `pure-admin-thin` 开始二次开发，先拉取代码并启动：

```bash
git clone https://github.com/pure-admin/pure-admin-thin.git
cd pure-admin-thin
pnpm install
pnpm dev
```

浏览器打开 `http://localhost:8848`，能看到默认的登录页面就说明前端跑起来了。

______________________________________________________________________

## 第二步：打通前后端

### 1. 修改开发环境变量

打开项目根目录的 `.env.development`，关闭本地 Mock 并配置接口前缀：

```dotenv
VITE_PORT = 8848
VITE_API_BASE_URL = /api
VITE_MOCK_ENABLE = false
```

### 2. 配置 Vite 开发代理

打开 `vite.config.ts`，加一段 `server.proxy`，把前端发往 `/api` 的请求自动转发到本机 8000 端口的 FastBrace：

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

### 3. 配置 Axios 响应拦截

打开 `src/utils/http/index.ts`，将 `baseURL` 指向 `import.meta.env.VITE_API_BASE_URL || "/api"`，并在响应拦截器中按 FastBrace 规范解包返回数据：

```ts
// 响应拦截器核心逻辑
const payload = response.data;
if (payload?.code === 200) {
  return payload.data !== undefined ? payload.data : payload;
}
// 非 200 时统一提示后端返回的错误原因
const msg = payload?.error_message || payload?.message || "请求失败";
message(msg, { type: "error" });
return Promise.reject(new Error(msg));
```

> [!TIP]
> 在列表里按“多个角色”筛选用户时，FastBrace 接收的查询参数格式是 `?role_ids=1&role_ids=2`。在 Axios 中加上 `paramsSerializer: params => qs.stringify(params, { arrayFormat: "repeat", skipNulls: true })` 即可兼容。

______________________________________________________________________

## 第三步：跑通用户账户增删改查与按钮权限

接下来我们直接调用 FastBrace 现成的接口：

| 功能清单        | FastBrace 接口                   | 入参 / 返回                                           |
| :-------------- | :------------------------------- | :---------------------------------------------------- |
| 分页查询用户    | `GET /users`                     | 支持按姓名、手机号、角色、状态筛选并返回分页数据      |
| 查看用户详情    | `GET /users/{user_id}`           | 点击编辑时获取完整用户信息用于表单回显                |
| 新增用户        | `POST /users`                    | 传账号基础信息与角色 ID 列表创建新用户                |
| 编辑用户        | `POST /users/{user_id}`          | 更新姓名、手机号、角色、头像等信息                    |
| 删除用户        | `DELETE /users/{user_id}`        | 删除指定账号（超管账号受保护不可删）                  |
| 批量启用 / 停用 | `POST /users/batch/status`       | 传 `{ user_id_list, status }`，停用时自动吊销在线令牌 |
| 修改用户密码    | `POST /users/{user_id}/password` | 重置指定用户的登录密码                                |
| 上传用户头像    | `POST /file/upload`              | 上传图片后返回文件信息，随用户表单一并提交            |

创建 `src/api/system/user.ts` 文件，完善如下代码：

```ts
import { http } from "@/utils/http";

// 分页查询用户列表
export const getUserListApi = (params?: Record<string, any>) =>
  http.request("get", "/users", { params });

// 获取用户详情
export const getUserDetailApi = (userId: number | string) =>
  http.request("get", `/users/${userId}`);

// 新增用户
export const createUserApi = (data: Record<string, any>) =>
  http.request("post", "/users", { data });

// 编辑用户
export const updateUserApi = (
  userId: number | string,
  data: Record<string, any>
) => http.request("post", `/users/${userId}`, { data });

// 删除用户
export const deleteUserApi = (userId: number | string) =>
  http.request("delete", `/users/${userId}`);

// 批量启用 / 停用
export const batchUserStatusApi = (userIds: number[], status: boolean) =>
  http.request("post", "/users/batch/status", {
    data: { user_id_list: userIds, status }
  });
```

### 配置按钮级权限

登录后将 FastBrace 返回的按钮权限码（如 `UserManage.Account:Add`、`UserManage.Account:ChangeStatus`）写入路由的 `meta.auths`，在页面模板中使用 `v-auth` 即可控制按钮显隐：

```html
<!-- 有新增权限才显示按钮 -->
<el-button
  v-auth="'UserManage.Account:Add'"
  type="primary"
  @click="openCreateDialog"
>
  新增用户
</el-button>

<!-- 有启停权限才显示批量操作按钮 -->
<el-button
  v-auth="'UserManage.Account:ChangeStatus'"
  @click="handleBatchStatus(false)"
>
  批量停用
</el-button>
```

### 联调验收清单

1. **动态菜单与路由挂载**
   使用 `admin` / `admin123456` 登录后，前端自动请求 `GET /permissions/user/detailed` 将权限树转换为动态路由，左侧导航栏渲染出「用户管理 → 账户 / 角色 / 部门」。

1. **多条件筛选与分页查询**
   在账户页按姓名、手机号、多选角色或状态检索时，Network 面板发出 `GET /api/users?page=1&page_size=10...`，返回的 `{ items, total }` 分页数据直接驱动表格与分页器刷新。

1. **表单新增、详情回显与头像上传**
   选择本地图片后先走 `POST /api/file/upload` 获取 `{ file_name, file_path }`，再随表单提交至 `POST /api/users`；点击「编辑」时通过 `GET /api/users/{user_id}` 拉取最新详情回显。

1. **批量启停与按钮权限显隐**
   勾选普通用户执行停用会调用 `POST /api/users/batch/status`，后端更新状态并立即吊销其在线 Token；切换为无 `UserManage.Account:Add` 等权限的普通角色登录时，对应按钮由 `v-auth` 自动隐藏。

______________________________________________________________________

## 常见问题

1. **上传头像时后端报 422 或收不到文件？**
   发 `FormData` 上传文件时不要在请求头里写死 `Content-Type: application/json`，删掉该请求头让浏览器自动带上 `multipart/form-data` 和边界字符串即可。

1. **登录后刷新页面，菜单突然消失了？**
   检查 `.env.development` 里 `VITE_MOCK_ENABLE` 是否已设为 `false`，以及 `getAsyncRoutes()` 是否正确对接了 FastBrace 的 `GET /permissions/user/detailed`。

1. **为什么不能停用或删除 `admin` 账号？**
   FastBrace 对 ID 为 `1` 的超级管理员做了保护，禁止自我停用或删除；测试这些操作时，先点击「新增用户」创建一个测试账号再操作。

## 下一步

用户管理与按钮权限模块完成后，后续就可以认真打磨业务功能了：

- 想看看 React + shadcn/ui 怎么配合 FastBrace 做**登录认证与修改密码**？接着看 [对接 shadcn-admin](./shadcn-admin.md)。
- 想看看 Vue 3 + Ant Design Vue 怎么配合 FastBrace 做**角色和权限树配置**？接着看 [对接 vue-vben-admin](./vben-admin.md)。
- 如果你习惯用 AI 辅助写代码，别忘了试试 FastBrace 内置的 AI Skill，一句话就能按同样风格帮你生成新模块接口和页面！
