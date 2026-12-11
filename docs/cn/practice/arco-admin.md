# 对接 Arco Design Pro (Vue)

FastBrace 的定位是**可对接任意前端**的后台服务框架，本文以开源前端方案 [Arco Design Pro Vue](https://arco.design/vue/docs/pro/permission)（Vue 3 + Arco Design + TypeScript + Vite）为例，介绍完整的前后端联调方案：响应协议适配、登录认证、服务端动态菜单与按钮权限对接以及部署上线。


## 准备工作

| 依赖       | 版本                                 | 说明               |
| ---------- | ------------------------------------ | ------------------ |
| Node.js    | 18+（建议 20+）                      | Arco Pro 构建环境  |
| pnpm / npm | 推荐 pnpm 8+                         | 包管理器           |
| 后端环境   | 见[快速开始](/intro/getting-started) | MySQL / Redis / uv |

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

使用官方 CLI 初始化 Arco Design Pro Vue 项目（选择 Vue 技术栈）：

```bash
npm init arco-design-pro my-arco-admin
cd my-arco-admin
pnpm install
pnpm dev
```

在 `config/vite.config.dev.ts` 中配置开发期代理，将 `/api` 转发到 FastBrace：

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

Arco Design Pro Vue 默认在 `src/api/interceptor.ts` 中将 `res.code === 20000` 判定为业务成功，且期望所有接口返回 `{ code, msg, data }`。FastBrace 的实际响应协议如下：

| 接口类型                                                   | FastBrace 实际响应结构                                                    | 适配方式                                                                           |
| ---------------------------------------------------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| 常规业务接口                                               | `{"code": 200, "message": "success", "data": ...}`                        | 将成功状态码判断从 `20000` 改为 `200`，错误提示字段兼容 `res.message \|\| res.msg` |
| 登录认证接口（`/login`、`/refresh-token`、`/switch-role`） | 扁平 JSON：`{"code": 200, "access_token": "...", "refresh_token": "..."}` | 无外层 `data` 字段，拦截器校验 `res.code === 200` 后直接返回 `res`                 |

修改 `src/api/interceptor.ts` 中的响应拦截器：

```ts
axios.interceptors.response.use(
  (response) => {
    const res = response.data;
    if (res.code !== 200) {
      Message.error({
        content: res.message || res.msg || '请求失败',
        duration: 5 * 1000,
      });
      if (res.code === 401) {
        // 触发重新登录或调用 /refresh-token
      }
      return Promise.reject(new Error(res.message || 'Error'));
    }
    return res;
  },
  (error) => Promise.reject(error),
);
```

## 第 3 步：对接登录认证

FastBrace 登录接口接收标准 JSON 请求体：

```ts
// src/api/user.ts
import axios from 'axios';

export interface LoginData {
  username: string;
  password: string;
  role_id?: number;
}

export interface FastBraceLoginRes {
  code: number;
  access_token: string;
  refresh_token: string;
}

export function login(data: LoginData) {
  return axios.post<any, FastBraceLoginRes>('/api/login', data);
}

export function logout(refreshToken: string) {
  return axios.post('/api/logout', { refresh_token: refreshToken });
}

export function getUserInfo() {
  return axios.get('/api/users/me');
}
```

前端适配要点：

1. **保存令牌**：在 `src/store/modules/user/index.ts` 中将 `res.access_token` 通过 `setToken()` 持久化，同时保存 `res.refresh_token` 供刷新与登出使用；
1. **携带令牌**：`src/api/interceptor.ts` 默认在请求头中注入 `Authorization: Bearer <token>`，与 FastBrace 完全一致；
1. **可选 RSA 加密**：若后端开启 `rsa.enabled`，登录前先请求 `GET /api/security/public-key` 加密 `password`，详见[加密通信](/advanced/encryption)。

## 第 4 步：对接服务端动态菜单与权限

根据 [Arco Design Pro Vue 权限控制官方文档](https://arco.design/vue/docs/pro/permission)，Arco Pro 支持**前端静态路由权限**与\*\*服务端动态菜单（`menuFromServer: true`）\*\*两种模式。对接 FastBrace 推荐开启服务端菜单模式。

### 1. 开启服务端菜单模式

在 `src/config/settings.json` 中开启 `menuFromServer`：

```json
{
  "menuFromServer": true
}
```

### 2. 字段映射规范

FastBrace 的 `GET /permissions/user/detailed` 返回已按当前角色过滤的权限树，与 Arco Pro 路由/菜单结构的对应关系如下：

| FastBrace 字段         | Arco Design Pro Vue 字段 | 说明                                                     |
| ---------------------- | ------------------------ | -------------------------------------------------------- |
| `route_path`           | `path`                   | 路由路径（如 `/system/account`）                         |
| `route_name`           | `name`                   | 唯一路由名称，需与本地注册路由或组件名一致               |
| `component`            | `component`              | `LAYOUT` 映射为 `DEFAULT_LAYOUT`，业务页面映射为视图路径 |
| `redirect`             | `redirect`               | 目录重定向地址                                           |
| `meta.locale` / `name` | `meta.locale`            | 国际化 key（无多语言需求时可直接填中文标题 `name`）      |
| `icon`                 | `meta.icon`              | 菜单图标                                                 |
| `sort_order`           | `meta.order`             | 菜单排序权重（数字越小越靠前）                           |
| `is_hidden`            | `meta.hideInMenu`        | 是否在左侧菜单隐藏                                       |
| `keep_alive`           | `meta.ignoreCache`       | 取反映射：`!keep_alive`                                  |
| `meta.requiresAuth`    | `meta.requiresAuth`      | 是否需要登录鉴权，默认 `true`                            |
| `children`             | `children`               | 子菜单节点                                               |
| `action[].code`        | 自定义按钮权限集合       | 供自定义 `v-permission` 指令或 `usePermission` Hook 使用 |

### 3. `getMenuList` 适配示例

在 `src/api/user.ts` 中改造 `getMenuList()`，对接 `GET /api/permissions/user/detailed`：

```ts
import axios from 'axios';
import type { RouteRecordNormalized } from 'vue-router';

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

function toArcoMenus(nodes: FastBracePermissionNode[]): RouteRecordNormalized[] {
  return nodes.map((node) => ({
    path: node.route_path || `/${node.code.toLowerCase()}`,
    name: node.route_name || node.code,
    redirect: node.redirect || undefined,
    meta: {
      ...(node.meta || {}),
      locale: node.meta?.locale || node.name,
      icon: node.icon || undefined,
      order: node.sort_order ?? 0,
      requiresAuth: node.meta?.requiresAuth ?? true,
      hideInMenu: node.is_hidden ?? false,
      ignoreCache: !(node.keep_alive ?? true),
      roles: ['*'],
    },
    children: node.children?.length ? toArcoMenus(node.children) : [],
  })) as unknown as RouteRecordNormalized[];
}

export async function getMenuList() {
  const res = await axios.get<any, { code: number; data: FastBracePermissionNode[] }>(
    '/api/permissions/user/detailed',
  );
  return {
    ...res,
    data: toArcoMenus(res.data || []),
  };
}
```

### 4. 按钮级权限扩展

Arco Pro 内置的 `v-permission` 指令默认基于角色（`roles`）判断；若需要对接 FastBrace 的细粒度操作码（如 `UserManage.Account:Add`），可在加载菜单时顺便将所有节点的 `action[].code` 收集到 `userStore.permissionCodes`，再扩展 `src/directive/permission/index.ts`：

```ts
// 校验逻辑示例：同时兼容角色编码与 FastBrace 操作权限码
const hasPermission = (requiredCodes: string[], userCodes: string[]) =>
  requiredCodes.some((code) => userCodes.includes(code));
```

页面中使用：

```vue
<a-button v-permission="['UserManage.Account:Add']" type="primary">
  新增账户
</a-button>
```

## 第 5 步：业务模块联调与部署

1. 后端按[架构指南](/advanced/architecture/api-layer)或 [Skill](/advanced/engineering/skill) 新增模块，在 `infrastructure/utils/permission_constants.py` 补全 `route_path`、`route_name`、`meta.locale` 后运行 `uv run python scripts/permission_init.py --force-recreate`；
1. 前端在 `src/router/routes/modules/` 中确保对应 `name` 的路由组件存在（Arco Pro 服务端菜单模式通过 `name` 匹配本地路由并生成菜单）；
1. 生产环境使用 Nginx 同域反代前端静态产物与 `/api/` 接口，后端容器部署见[部署指南](/advanced/engineering/deployment-guide)。

## 常见问题

### 1. 登录后提示接口报错或一直停留在登录页

检查 `src/api/interceptor.ts` 是否已将成功码从 Arco 默认的 `20000` 修改为 FastBrace 的 `200`，以及 `login()` 中是否正确读取扁平字段 `res.access_token`。

### 2. 开启 `menuFromServer: true` 后左侧菜单为空

检查 `GET /api/permissions/user/detailed` 是否返回了数据，以及 `src/router/guard/serverPermission.ts` 中路由白名单与节点 `name` 是否和本地路由表一致。

### 3. 菜单显示的是 `menu.system.account` 而不是中文

`meta.locale` 用于 Arco Pro 的 `vue-i18n` 翻译。如果项目未配置对应的国际化词条，直接在适配器中将 `locale` 设为 `node.name` 即可显示中文名称。

## 下一步

- 后端权限模型详解：[权限系统](/advanced/permission)
- 对接其他主流前端：[Vben Admin](/practice/vben-admin)、[Pure Admin](/practice/pure-admin)、[shadcn-admin](/practice/shadcn-admin)
- 用 AI 加速前后端联调：[Skill](/advanced/engineering/skill)、[MCP](/advanced/engineering/mcp)
