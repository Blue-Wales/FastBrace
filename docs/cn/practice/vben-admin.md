# 对接 vue-vben-admin（Vue 3 + Ant Design Vue）

如果你熟悉用 Vue 3 开发中后台系统，那么应该了解过 [vue-vben-admin](https://github.com/vbenjs/vue-vben-admin)，一款功能完善、内置动态菜单与权限体系的中后台前端框架。

这篇指南会以最核心的 **「后端动态菜单、角色树与权限配置」** 为例，带你从零跑通整套流程。

## 前置准备

开始前，确认你手头已经准备好两样东西：

- **FastBrace 后端已启动**：本地运行在 `http://127.0.0.1:8000`，并且跑过初始化脚本（默认超级管理员账号是 `admin`，密码 `admin123456`，具体可看 [快速开始](../intro/getting-started.md)）。

- **Node.js 20+ 与 pnpm**：Vben 采用 Monorepo 结构，需要使用 `pnpm` 安装依赖。

______________________________________________________________________

## 第一步：拉取并启动 vue-vben-admin

这里以常用的 Ant Design Vue 版本（`apps/web-antd`）为例，拉取代码并启动：

```bash
git clone https://github.com/vbenjs/vue-vben-admin.git
cd vue-vben-admin
pnpm install
pnpm dev:antd
```

浏览器打开 `http://localhost:5555`，能看到默认的登录页面就说明前端跑起来了。

______________________________________________________________________

## 第二步：打通前后端

### 1. 修改开发环境变量

打开 `apps/web-antd/.env.development`，关闭内置 Mock 服务并配置接口前缀：

```dotenv
VITE_PORT=5555
VITE_GLOB_API_URL=/api
VITE_NITRO_MOCK=false
```

### 2. 配置 Vite 开发代理

打开 `apps/web-antd/vite.config.ts`，加一段 `server.proxy`，把前端发往 `/api` 的请求自动转发到本机 8000 端口的 FastBrace：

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

### 3. 开启后端菜单并配置响应拦截

打开 `apps/web-antd/src/preferences.ts`，开启后端动态菜单模式：

```ts
export const overridesPreferences = defineOverridesPreferences({
  app: {
    accessMode: 'backend',
    defaultHomePath: '/dashboard',
    enableRefreshToken: true,
  },
});
```

打开 `apps/web-antd/src/api/request.ts`，在响应拦截器中对齐 FastBrace 的返回结构：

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
> 注意这里 `res?.data !== undefined ? res.data : res`，FastBrace 的普通业务接口（如 `/role/tree`）把内容放在 `data` 里，而登录接口（如 `/login`）是直接平铺返回 `access_token` 的，这样写两类接口都能顺畅兼容。

______________________________________________________________________

## 第三步：跑通动态菜单、角色树与权限配置

接下来我们直接调用 FastBrace 现成的接口：

| 功能清单               | FastBrace 接口                                                              | 入参 / 返回                                   |
| :--------------------- | :-------------------------------------------------------------------------- | :-------------------------------------------- |
| 获取当前用户菜单       | `GET /permissions/user/detailed`                                            | 返回带路由、图标和按钮权限码的菜单树          |
| 查看角色层级树         | `GET /role/tree?role_id=1`                                                  | 从超级管理员根节点展开所有角色                |
| 新增 / 编辑 / 删除角色 | `POST /role/add`、`POST /role/edit`、`DELETE /role/delete`                  | 维护角色基本信息与父子层级关系                |
| 获取指定角色权限       | `GET /permissions/role/{role_id}`                                           | 返回每个模块当前已勾选的权限等级              |
| 保存角色权限配置       | `POST /permissions/role/save`                                               | 传 `{ role_id, permissions }`，保存后立即生效 |
| 角色成员管理           | `POST /role/user_list`、`POST /role/add_users`、`DELETE /role/delete_users` | 分页查看成员，支持批量添加或移除用户          |

创建 `apps/web-antd/src/api/system/role.ts` 文件，完善如下代码：

```ts
import { requestClient } from '#/api/request';

// 获取角色层级树
export const getRoleTreeApi = (roleId = 1) =>
  requestClient.get('/role/tree', { params: { role_id: roleId } });

// 获取指定角色的权限配置
export const getRolePermissionTreeApi = (roleId: number) =>
  requestClient.get(`/permissions/role/${roleId}`);

// 保存角色权限配置
export const saveRolePermissionsApi = (data: {
  role_id: number;
  permissions: Record<string, number[]>;
}) => requestClient.post('/permissions/role/save', data);

// 查询角色下的用户（unregistered=true 表示查询未绑定该角色的候选人）
export const getRoleUserListApi = (data: {
  role_id: number;
  page?: number;
  page_size?: number;
  unregistered?: boolean;
}) => requestClient.post('/role/user_list', data);
```

### 实际联调效果

#### 1. 登录后自动渲染后端动态菜单

使用 `admin` / `admin123456` 登录进入系统后，Vben 会自动调用 `GET /permissions/user/detailed`，把 FastBrace 返回的菜单树渲染成左侧导航栏（如「仪表盘」「用户管理 → 账户 / 角色 / 部门」），并自动收集按钮级权限码。

![vue-vben-admin 动态菜单渲染效果](../../assets/vben-admin/01-dynamic-menu.png)

*对应图片路径：`docs/assets/vben-admin/01-dynamic-menu.png`（直接替换同名图片即可生效）*

#### 2. 角色层级树浏览与新建角色

点击左侧「用户管理 → 角色」，左侧展示从 `GET /role/tree` 加载的角色层级树。点击「新增下级角色」可创建新角色（例如“运营专员”），也可以随时编辑或删除自定义角色。

![vue-vben-admin 角色层级树页面](../../assets/vben-admin/02-role-tree.png)

*对应图片路径：`docs/assets/vben-admin/02-role-tree.png`（直接替换同名图片即可生效）*

#### 3. 勾选权限并实时保存

在左侧选中任意角色后，右侧「权限配置」页签会自动展示该角色在各个模块下的权限开关（查看、操作、管理）。调整勾选后点击「保存权限配置」，调用 `POST /permissions/role/save` 写入数据库，对应角色用户重新登录后菜单与按钮立刻更新。

![vue-vben-admin 角色权限勾选与保存](../../assets/vben-admin/03-role-permissions.png)

*对应图片路径：`docs/assets/vben-admin/03-role-permissions.png`（直接替换同名图片即可生效）*

#### 4. 给角色分配或移除成员

切换到「关联成员」页签，可以查看当前角色下已绑定的所有用户。点击「添加成员」弹窗，FastBrace 会自动筛选出尚未加入该角色的候选用户，勾选提交即可完成批量分配。

![vue-vben-admin 角色成员管理](../../assets/vben-admin/04-role-members.png)

*对应图片路径：`docs/assets/vben-admin/04-role-members.png`（直接替换同名图片即可生效）*

______________________________________________________________________

## 常见问题

1. **改完接口配置后，登录还是走了假数据？**
   检查 `apps/web-antd/.env.development` 里的 `VITE_NITRO_MOCK` 是否已改成 `false`，改完后记得重启 `pnpm dev:antd`。

1. **后端返回了菜单，但页面点进去是空白或 404？**
   检查菜单里配置的 `component` 路径在 `apps/web-antd/src/views/` 下是否存在对应的 `.vue` 文件（例如 `/system/role/index` 对应 `src/views/system/role/index.vue`）。

1. **为什么超级管理员角色不能删除？**
   这是 FastBrace 后端内置的安全保护，防止误删导致系统无法登录管理。测试增删改时，建议先新建一个普通下级角色再操作。

## 下一步

角色与权限基础模块完成后，后续就可以认真打磨业务功能了：

- 想看看 React + shadcn/ui 怎么配合 FastBrace 做**登录认证与修改密码**？接着看 [对接 shadcn-admin](./shadcn-admin.md)。
- 想看看 Vue 3 + Element Plus 怎么配合 FastBrace 做**完整的用户增删改查**？接着看 [对接 vue-pure-admin](./pure-admin.md)。
- 如果你习惯用 AI 辅助写代码，别忘了试试 FastBrace 内置的 AI Skill，一句话就能按同样风格帮你生成新模块接口和页面！
