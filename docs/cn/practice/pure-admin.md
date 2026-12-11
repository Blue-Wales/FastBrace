# 对接 Pure Admin

FastBrace 的定位是**可对接任意前端**的后台服务框架，本文以开源前端方案 [vue-pure-admin](https://pure-admin.cn/pages/RBAC/)（Vue 3 + Element Plus + TypeScript + Vite）为例，介绍完整的前后端联调方案：响应协议适配、登录与无感刷新、RBAC 异步路由与按钮权限对接以及部署上线。


## 准备工作

| 依赖     | 版本                                 | 说明                      |
| -------- | ------------------------------------ | ------------------------- |
| Node.js  | 18+（建议 20+）                      | Pure Admin 构建环境       |
| pnpm     | 9+                                   | Pure Admin 推荐的包管理器 |
| 后端环境 | 见[快速开始](/intro/getting-started) | MySQL / Redis / uv        |

## 第 1 步：启动 FastBrace

```bash
# 1. 初始化数据库与超级管理员账号
uv run python scripts/init_database.py

# 2. 初始化权限资源与前端路由元数据
uv run python scripts/permission_init.py

# 3. 启动后端服务
uv run python main.py server api
```

启动后访问 `http://127.0.0.1:8000/docs` 确认 Swagger 文档可用。

## 第 2 步：配置前端代理与响应协议适配

克隆并启动 `pure-admin-thin`（或完整版 `vue-pure-admin`）：

```bash
git clone https://github.com/pure-admin/pure-admin-thin.git
cd pure-admin-thin
pnpm install
pnpm dev
```

在 `vite.config.ts` 中配置后端接口代理：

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

### 响应协议适配说明

Pure Admin 官方 Mock 默认返回 `{ success: true, data: ... }`，而 FastBrace 的实际响应协议为状态码风格：

| 接口类型                                   | FastBrace 实际响应结构                                                    | 适配方式                                                                              |
| ------------------------------------------ | ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| 常规业务接口                               | `{"code": 200, "message": "success", "data": ...}`                        | 在 `src/utils/http/index.ts` 中按 `code === 200` 判定成功，可按需补齐 `success: true` |
| 登录认证接口（`/login`、`/refresh-token`） | 扁平 JSON：`{"code": 200, "access_token": "...", "refresh_token": "..."}` | 登录函数直接读取 `res.access_token`、`res.refresh_token`                              |

在 `src/api/user.ts` 中封装适配函数，将 FastBrace 的登录结果转为 Pure Admin `setToken()` 期望的结构：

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

## 第 3 步：对接登录认证与请求头

1. **请求头携带 Token**：Pure Admin 在 `src/utils/http/index.ts` 中默认通过 `formatToken(data.accessToken)` 自动拼接 `Authorization: Bearer <accessToken>`，与 FastBrace 的 OAuth2 Bearer 方案直接匹配；
1. **获取当前角色与用户信息**：登录成功后可调用 `GET /api/current-role` 与 `GET /api/users/me` 补全 `userStore` 中的角色编码与资料；
1. **退出登录**：在 `userStore.logOut()` 中调用 `POST /api/logout`（JSON 请求体传入 `{"refresh_token": "..."}`）撤销服务端刷新令牌；
1. **可选 RSA 密码加密**：开启后端 RSA 时，先调用 `GET /api/security/public-key` 获取公钥加密 `password` 后再提交 `POST /api/login`，详见[加密通信](/advanced/encryption)。

## 第 4 步：对接 RBAC 动态路由与按钮权限

根据 [Pure Admin RBAC 权限控制官方文档](https://pure-admin.cn/pages/RBAC/)，Pure Admin 通过 `getAsyncRoutes` 从后端拉取异步路由树，并通过每个路由节点 `meta` 中的 `roles`（页面级权限）与 `auths`（按钮级权限）控制菜单与元素显隐。

### 1. 字段映射规范

FastBrace 的 `GET /permissions/user/detailed` 接口已按当前用户权限过滤好节点树，与 Pure Admin 路由结构的对应关系如下：

| FastBrace 字段  | Pure Admin 字段  | 说明                                                                                            |
| --------------- | ---------------- | ----------------------------------------------------------------------------------------------- |
| `route_path`    | `path`           | 路由路径（如 `/system/account`）                                                                |
| `route_name`    | `name`           | 唯一路由名（需与对应 `.vue` 的 `defineOptions({ name })` 一致）                                 |
| `component`     | `component`      | `LAYOUT` 留空（由 Pure Admin 自动套用 Layout），子页面去掉前导 `/`（如 `system/account/index`） |
| `redirect`      | `redirect`       | 目录重定向地址                                                                                  |
| `name`          | `meta.title`     | 菜单标题                                                                                        |
| `icon`          | `meta.icon`      | 菜单图标（Pure Admin 原生支持 Iconify，如 `lucide:users`）                                      |
| `sort_order`    | `meta.rank`      | 顶层菜单排序号（越小越靠前）                                                                    |
| `is_hidden`     | `meta.showLink`  | 取反映射：`!is_hidden`                                                                          |
| `keep_alive`    | `meta.keepAlive` | 是否开启页面缓存                                                                                |
| `action[].code` | `meta.auths`     | 当前页面下所有按钮权限编码数组，如 `["UserManage.Account:Add"]`                                 |
| `children`      | `children`       | 子路由列表                                                                                      |

### 2. `getAsyncRoutes` 适配示例

在 `src/api/routes.ts` 中对接 FastBrace 的 `/api/permissions/user/detailed`，并在前端完成结构转换：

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

> 说明：由于 FastBrace 的 `/permissions/user/detailed` 接口已经按当前登录用户的角色过滤完毕，转换后的路由无需再强制填写 `meta.roles`，Pure Admin 会直接挂载有权限的路由并将每个页面的 `meta.auths` 注册到按钮权限体系中。

### 3. 按钮级权限控制

Pure Admin 会自动解析当前路由 `meta.auths`，页面中可直接使用官方提供的三种鉴权方式：

```vue
<template>
  <!-- 1. 指令方式 -->
  <el-button v-auth="'UserManage.Account:Add'">新增账户</el-button>

  <!-- 2. 组件方式 -->
  <Auth value="UserManage.Account:Delete">
    <el-button type="danger">删除账户</el-button>
  </Auth>

  <!-- 3. 函数方式 -->
  <el-button v-if="hasAuth('UserManage.Account:Edit')">编辑账户</el-button>
</template>

<script setup lang="ts">
import { hasAuth } from '@/router/utils';
</script>
```

## 第 5 步：业务模块联调与部署

1. 新增业务模块时，在后端按 [Skill](/advanced/engineering/skill) 完成模块代码并在 `infrastructure/utils/permission_constants.py` 中配置 `route_path`、`component` 与 `permission_map`；
1. 执行 `uv run python scripts/permission_init.py --force-recreate` 刷新权限表；
1. 在 Pure Admin `src/views/` 对应路径下创建页面，重新登录即可自动出现菜单并生效按钮权限；
1. 生产环境采用 Nginx 同域反代（前端静态目录 + `/api/` 转发至 FastBrace），后端容器部署见[部署指南](/advanced/engineering/deployment-guide)。

## 常见问题

### 1. 页面切换后 KeepAlive 缓存不生效

Pure Admin 要求后端返回的 `route_name` 与 `.vue` 组件内部 `defineOptions({ name: 'UserManageAccount' })` 完全一致，且 `keep_alive` 为 `true`。

### 2. 刷新页面后动态路由丢失或跳 404

检查 `getAsyncRoutes` 返回结构是否包含 `{ success: true, data: [...] }`，并确认 `src/router/utils.ts` 中的 `initRouter()` 在路由守卫里正常执行且未因 `code` 判定差异抛出异常。

### 3. 按钮权限 `v-auth` 不生效

Pure Admin 的 `v-auth` 读取的是当前路由节点的 `meta.auths`（不是全局平铺数组），请确保转换适配器将 `node.action` 中的 `code` 挂载到了对应叶子页面节点的 `meta.auths` 上。

## 下一步

- 后端权限模型详解：[权限系统](/advanced/permission)
- 对接其他主流前端：[Vben Admin](/practice/vben-admin)、[Arco Design Pro](/practice/arco-admin)、[shadcn-admin](/practice/shadcn-admin)
- 用 AI 加速前后端联调：[Skill](/advanced/engineering/skill)、[MCP](/advanced/engineering/mcp)
