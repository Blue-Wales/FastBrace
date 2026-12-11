# 对接 Vben Admin

FastBrace 的定位是**可对接任意前端**的后台服务框架，本文以开源前端方案 [Vben Admin v5](https://doc.vben.pro/guide/in-depth/access.html)（Vue 3 + TypeScript + Vite）为例，介绍完整的前后端联调方案：响应协议适配、登录认证、RSA 密码加密、后端动态菜单与按钮权限对接以及部署上线。


## 准备工作

| 依赖     | 版本                                 | 说明                   |
| -------- | ------------------------------------ | ---------------------- |
| Node.js  | 20+                                  | Vben Admin v5 构建环境 |
| pnpm     | 9+                                   | Vben 推荐的包管理器    |
| 后端环境 | 见[快速开始](/intro/getting-started) | MySQL / Redis / uv     |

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

> 后端 CORS 中间件默认 `allow_origins=["*"]`，本地联调不会被跨域拦截；生产环境建议按域名收紧，或直接走 Nginx 同域反代。

## 第 2 步：配置前端代理与响应协议适配

克隆并启动 Vben Admin v5：

```bash
git clone https://github.com/vbenjs/vue-vben-admin.git
cd vue-vben-admin
pnpm install
pnpm dev:antd
```

在对应应用目录（如 `apps/web-antd/`）的 `.env.development` 与 `vite.config.mts` 中配置接口代理：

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

### 响应协议适配说明

Vben Admin 默认期望业务接口返回 `{ code: 0, data, message }`，而 FastBrace 的实际响应协议如下：

| 接口类型                                                   | FastBrace 实际响应结构                                                    | 适配方式                                                             |
| ---------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 常规业务接口（如 `/permissions/**`、`/users/**`）          | `{"code": 200, "message": "success", "data": ...}`                        | 响应拦截器中将 `code === 200` 判定为成功并解包 `data`                |
| 登录认证接口（`/login`、`/refresh-token`、`/switch-role`） | 扁平 JSON：`{"code": 200, "access_token": "...", "refresh_token": "..."}` | 无外层 `data` 包装，拦截器判断 `data === undefined` 时直接返回原对象 |

在 Vben 的请求客户端配置（`src/api/request.ts`）中按如下方式适配 `defaultResponseInterceptor`：

```ts
client.addResponseInterceptor({
  fulfilled: (response) => {
    const payload = response.data;
    if (payload && payload.code === 200) {
      return payload.data !== undefined ? payload.data : payload;
    }
    throw Object.assign(new Error(payload?.message || '请求失败'), { response });
  },
});
```

## 第 3 步：对接登录认证

FastBrace 的认证接口统一采用 **JSON 请求体** 签发 JWT：

```text
POST /login        Content-Type: application/json
{
  "username": "admin",
  "password": "admin123456",   // 开启 RSA 时传公钥加密后的密文
  "role_id": null              // 可选：多角色用户指定登录角色
}

响应：
{
  "code": 200,
  "access_token": "...",
  "refresh_token": "..."
}
```

前端适配要点：

1. **登录请求**：Vben 默认即为 JSON 提交，直接对接 `POST /login`，从响应中取出 `access_token` 和 `refresh_token` 存入 Auth Store；
1. **令牌携带**：后续请求在请求头携带 `Authorization: Bearer <access_token>`；
1. **令牌刷新**：`access_token` 过期后，调用 `POST /refresh-token`（JSON 请求体 `{"refresh_token": "..."}`）换取新令牌；
1. **退出登录**：调用 `POST /logout`（需携带 `Bearer Token` 且 JSON 请求体传入 `{"refresh_token": "..."}`）；
1. **多角色切换**：调用 `POST /switch-role`（JSON 请求体 `{"role_id": 2}`），可在 Vben 顶栏扩展「切换角色」入口。

### 可选：开启 RSA 密码加密

如果后端开启了 RSA 加密（见[加密通信](/advanced/encryption)），登录流程为：

```text
1. GET /security/public-key   →  获取 public_key 与 fingerprint
2. 前端使用公钥加密密码（RSA-OAEP-SHA256）
3. POST /login 提交密文
```

当后端 `rsa.enabled` 关闭时，前端可直接提交明文密码。

## 第 4 步：对接动态菜单与权限

根据 [Vben Admin 权限控制官方文档](https://doc.vben.pro/guide/in-depth/access.html)，Vben v5 支持前端模式（`frontend`）、后端模式（`backend`）与混合模式（`mixed`）。对接 FastBrace 推荐使用**后端模式**，由后端统一下发菜单树与按钮权限。

### 1. 开启 Vben 后端权限模式

在应用偏好设置 `src/preferences.ts` 中配置：

```ts
import { defineOverridesPreferences } from '@vben/preferences';

export const overridesPreferences = defineOverridesPreferences({
  app: {
    accessMode: 'backend',
  },
});
```

### 2. 字段映射规范

FastBrace 的 `GET /permissions/user/detailed` 接口返回当前登录用户有权限的树形节点，已内置前端路由与菜单元数据，与 Vben v5 路由结构的对应关系如下：

| FastBrace 字段  | Vben Admin v5 字段          | 说明                                                          |
| --------------- | --------------------------- | ------------------------------------------------------------- |
| `route_path`    | `path`                      | 路由路径（如 `/system/account`）                              |
| `route_name`    | `name`                      | 全局唯一路由名（驱动 Tabs 与 KeepAlive）                      |
| `component`     | `component`                 | `LAYOUT` 映射为 `BasicLayout`，业务页面映射为视图路径         |
| `redirect`      | `redirect`                  | 目录默认重定向路径                                            |
| `name`          | `meta.title`                | 菜单显示标题（若需国际化可优先读 `meta.locale`）              |
| `icon`          | `meta.icon`                 | Iconify 图标（如 `lucide:users`）                             |
| `sort_order`    | `meta.order`                | 菜单排序号，数字越小越靠前                                    |
| `is_hidden`     | `meta.hideInMenu`           | 是否在左侧菜单隐藏                                            |
| `keep_alive`    | `meta.keepAlive`            | 是否开启页面缓存                                              |
| `meta`          | `meta` 其余属性             | 透传 `activeMenu`、`iframeSrc`、`menuVisibleWithForbidden` 等 |
| `children`      | `children`                  | 子菜单模块                                                    |
| `action[].code` | 权限码列表（`accessCodes`） | 按钮级权限编码，如 `UserManage.Account:Add`                   |

### 3. 前端转换适配器示例

在 `src/router/access.ts` 中调用 `GET /permissions/user/detailed`，将 FastBrace 节点树转换为 Vben 路由树，并提取全量按钮权限码：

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

### 4. 按钮级权限控制

将 `extractVbenAccessCodes` 提取出的权限码写入 Vben 的 `accessStore.setAccessCodes(codes)` 后，页面中即可直接使用 Vben 官方鉴权 API：

```vue
<template>
  <!-- 指令方式 -->
  <Button v-access:code="'UserManage.Account:Add'">新增账户</Button>

  <!-- 组件方式 -->
  <AccessControl :codes="['UserManage.Account:Delete']" type="code">
    <Button danger>删除账户</Button>
  </AccessControl>
</template>
```

## 第 5 步：业务模块联调

登录与动态菜单打通后，业务模块按「一后端模块 + 一前端页面」的方式推进：

1. 后端：按[架构指南](/advanced/architecture/api-layer)或 [Skill](/advanced/engineering/skill) 生成模块接口，并在 `infrastructure/utils/permission_constants.py` 中补充新模块的 `route_path`、`component` 等菜单配置后执行 `uv run python scripts/permission_init.py --force-recreate`；
1. 前端：在 `src/api/` 下按模块封装请求，在 `src/views/` 下按 `component` 路径创建页面组件；
1. 联调：打开 Swagger（`/docs`）与前端页面并行验证，或让 AI 通过 [MCP](/advanced/engineering/mcp) 自动验证接口契约。

## 第 6 步：部署上线

生产环境推荐 Nginx 同域反代，规避跨域与 Cookie 问题：

```nginx
server {
    listen 80;
    server_name admin.example.com;

    # 前端静态资源（Vben 构建产物）
    location / {
        root /var/www/vben-dist;
        try_files $uri $uri/ /index.html;
    }

    # 后端 API 反代
    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

后端容器化部署见[部署指南](/advanced/engineering/deployment-guide)，自动化发布流程见[CI/CD 流水线说明](/advanced/engineering/cicd-pipeline)。

## 常见问题

### 1. 登录成功但取不到 `access_token`

FastBrace 的 `/login` 接口返回扁平 JSON（`{"code": 200, "access_token": "...", "refresh_token": "..."}`），没有外层 `data` 字段。如果 Vben 的响应拦截器无条件 `return response.data.data`，会返回 `undefined`。请按本文第 2 步的拦截器写法兼容扁平结构。

### 2. 接口返回 401

检查请求头是否携带 `Authorization: Bearer <access_token>`；令牌过期需调用 `POST /refresh-token`；开发期也常因 Vite 代理未生效导致请求打到前端自身端口。

### 3. 动态路由注册成功但页面空白

检查 `permission_constants.py` 中配置的 `component` 路径是否与 Vben 的 `src/views/` 目录文件一一对应，且顶层目录节点的 `component` 已在适配器中映射为 `BasicLayout`。

### 4. 权限按钮不显示

确认后端返回的 `action[].code`（如 `UserManage.Account:Add`）与前端 `v-access:code` 编码完全一致，注意大小写与冒号分隔符。

## 下一步

- 后端权限模型详解：[权限系统](/advanced/permission)
- 对接其他主流前端：[Pure Admin](/practice/pure-admin)、[Arco Design Pro](/practice/arco-admin)、[shadcn-admin](/practice/shadcn-admin)
- 用 AI 加速前后端联调：[Skill](/advanced/engineering/skill)、[MCP](/advanced/engineering/mcp)
