# 对接 shadcn-admin

FastBrace 的定位是**可对接任意前端**的后台服务框架，除了 Vue 生态，也可以无缝对接现代 React 后台方案。本文以 GitHub 高星开源模板 [shadcn-admin](https://github.com/satnaing/shadcn-admin)（React + TypeScript + Tailwind CSS + shadcn/ui + TanStack Router + Zustand）为例，介绍完整的前后端联调方案：响应协议适配、认证与路由守卫、动态侧边栏菜单与按钮级权限对接。


## 准备工作

| 依赖     | 版本                                 | 说明                  |
| -------- | ------------------------------------ | --------------------- |
| Node.js  | 20+                                  | shadcn-admin 构建环境 |
| pnpm     | 9+                                   | 推荐包管理器          |
| 后端环境 | 见[快速开始](/intro/getting-started) | MySQL / Redis / uv    |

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

## 第 2 步：配置前端代理与请求封装

克隆并启动 `shadcn-admin`：

```bash
git clone https://github.com/satnaing/shadcn-admin.git
cd shadcn-admin
pnpm install
pnpm dev
```

在 `vite.config.ts` 中添加 `/api` 反向代理，转发到 FastBrace：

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

`shadcn-admin` 本身不强绑定特定后端协议，通常通过 `axios` 或 `fetch` + TanStack Query 发请求。对接 FastBrace 时只需注意两类响应格式：

| 接口类型                                                   | FastBrace 实际响应结构                                                    | 适配方式                                                              |
| ---------------------------------------------------------- | ------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| 常规业务接口（如 `/permissions/**`、`/users/**`）          | `{"code": 200, "message": "success", "data": ...}`                        | 统一客户端校验 `code === 200` 后返回 `payload.data`                   |
| 登录认证接口（`/login`、`/refresh-token`、`/switch-role`） | 扁平 JSON：`{"code": 200, "access_token": "...", "refresh_token": "..."}` | 无外层 `data`，拦截器判断 `payload.data !== undefined` 再决定是否解包 |

创建 `src/lib/api-client.ts`：

```ts
import axios from 'axios';
import { useAuthStore } from '@/stores/auth-store';

export const apiClient = axios.create({
  baseURL: '/api',
  timeout: 15000,
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().auth.accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use((response) => {
  const payload = response.data;
  if (payload && payload.code === 200) {
    return payload.data !== undefined ? payload.data : payload;
  }
  return Promise.reject(new Error(payload?.message || '请求失败'));
});
```

## 第 3 步：对接登录认证与 TanStack Router 守卫

`shadcn-admin` 使用 **Zustand** 管理认证状态（`src/stores/auth-store.ts`），并通过 **TanStack Router** 的文件路由布局 `src/routes/_authenticated/route.tsx` 中的 `beforeLoad` 保护所有登录后页面。

### 1. 登录接口对接

在登录表单提交逻辑中调用 FastBrace 的 `POST /api/login`（JSON 请求体）：

```ts
interface LoginResponse {
  code: number;
  access_token: string;
  refresh_token: string;
}

export async function loginWithFastBrace(username: string, password: string) {
  const res = await apiClient.post<any, LoginResponse>('/login', {
    username,
    password,
  });
  useAuthStore.getState().auth.setAccessToken(res.access_token);
  localStorage.setItem('fastbrace_refresh_token', res.refresh_token);
  return res;
}
```

> 若后端开启了 RSA 密码加密（见[加密通信](/advanced/encryption)），提交前先请求 `GET /api/security/public-key` 对 `password` 加密。

### 2. 保护路由守卫

在 `src/routes/_authenticated/route.tsx` 中利用 `beforeLoad` 校验登录态：

```tsx
import { createFileRoute, redirect } from '@tanstack/react-router';
import { useAuthStore } from '@/stores/auth-store';

export const Route = createFileRoute('/_authenticated')({
  beforeLoad: ({ location }) => {
    const { accessToken } = useAuthStore.getState().auth;
    if (!accessToken) {
      throw redirect({
        to: '/sign-in',
        search: { redirect: location.href },
      });
    }
  },
});
```

## 第 4 步：对接动态侧边栏菜单与按钮权限

与 Vue 后台动态 `addRoute` 不同，`shadcn-admin` 采用 **TanStack Router 文件路由**（`src/routes/_authenticated/**`）+ **集中式侧边栏配置**（`src/components/layout/data/sidebar-data.ts` 中的 `navGroups`）。对接 FastBrace 时，最清晰的做法是：

1. **页面路由**：仍由 TanStack Router 文件系统定义（保持完整类型安全）；
1. **侧边栏菜单（`navGroups`）与路由权限**：登录后拉取 `GET /api/permissions/user/detailed`，动态生成 `navGroups` 并同步过滤无权限菜单；
1. **按钮级权限**：收集树中所有 `action[].code`，封装 `<Can code="...">` 组件或 `useHasPermission` Hook 控制按钮显隐。

### 1. 字段映射规范

| FastBrace 字段  | shadcn-admin 字段   | 说明                                                             |
| --------------- | ------------------- | ---------------------------------------------------------------- |
| `name`          | `title`             | 侧边栏菜单标题                                                   |
| `route_path`    | `url`               | 跳转路径（对应 `src/routes/_authenticated/` 下的路由路径）       |
| `icon`          | `icon`              | 通过图标映射表将 `lucide:users` 等标识映射为 `lucide-react` 组件 |
| `sort_order`    | 数组顺序            | 后端已按 `(sort_order, entity_id)` 排好序                        |
| `is_hidden`     | 过滤条件            | `is_hidden === true` 时不渲染进侧边栏                            |
| `meta.group`    | `navGroups[].title` | 侧边栏分组名称（如「概览」、「系统管理」）                       |
| `meta.badge`    | `badge`             | 可选徽标文本                                                     |
| `children`      | `items`             | 折叠子菜单项                                                     |
| `action[].code` | `permissionCodes`   | 按钮级权限编码，如 `UserManage.Account:Add`                      |

### 2. 菜单转换适配器与图标映射示例

创建 `src/lib/fastbrace-menu-adapter.ts`：

```ts
import {
  Building2,
  Folder,
  LayoutDashboard,
  ShieldCheck,
  UserCog,
  Users,
  type LucideIcon,
} from 'lucide-react';
import type { NavGroup, NavItem } from '@/components/layout/types';

export interface FastBracePermissionNode {
  code: string;
  name: string;
  route_path?: string | null;
  icon?: string | null;
  is_hidden?: boolean;
  meta?: Record<string, any> | null;
  children?: FastBracePermissionNode[];
  action?: FastBracePermissionNode[];
}

const ICON_MAP: Record<string, LucideIcon> = {
  'lucide:layout-dashboard': LayoutDashboard,
  'lucide:users': Users,
  'lucide:user-cog': UserCog,
  'lucide:shield-check': ShieldCheck,
  'lucide:building-2': Building2,
};

function toNavItem(node: FastBracePermissionNode): NavItem {
  const icon = (node.icon && ICON_MAP[node.icon]) || Folder;
  const visibleChildren = (node.children || []).filter((c) => !c.is_hidden);

  if (visibleChildren.length > 0) {
    return {
      title: node.name,
      icon,
      items: visibleChildren.map((child) => ({
        title: child.name,
        url: (child.route_path || '/') as any,
        icon: (child.icon && ICON_MAP[child.icon]) || undefined,
      })),
    };
  }

  return {
    title: node.name,
    url: (node.route_path || '/') as any,
    icon,
    badge: node.meta?.badge,
  };
}

export function transformToShadcnNavGroups(nodes: FastBracePermissionNode[]): NavGroup[] {
  const groupMap = new Map<string, NavItem[]>();

  for (const node of nodes) {
    if (node.is_hidden) continue;
    const groupTitle = node.meta?.group || '业务功能';
    const items = groupMap.get(groupTitle) || [];
    items.push(toNavItem(node));
    groupMap.set(groupTitle, items);
  }

  return Array.from(groupMap.entries()).map(([title, items]) => ({
    title,
    items,
  }));
}

export function extractPermissionCodes(nodes: FastBracePermissionNode[]): string[] {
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

### 3. 按钮级权限组件示例

在登录后将 `extractPermissionCodes(tree)` 存入 Zustand（如 `usePermissionStore`），页面中通过轻量 `<Can>` 组件控制操作按钮：

```tsx
import type { ReactNode } from 'react';
import { usePermissionStore } from '@/stores/permission-store';

export function Can({ code, children }: { code: string; children: ReactNode }) {
  const codes = usePermissionStore((s) => s.codes);
  if (!codes.includes(code)) return null;
  return <>{children}</>;
}

// 页面中使用
// <Can code="UserManage.Account:Add">
//   <Button>新增账户</Button>
// </Can>
```

## 第 5 步：业务模块联调与部署

1. 后端按[架构指南](/advanced/architecture/api-layer)或 [Skill](/advanced/engineering/skill) 完成新模块接口，并在 `infrastructure/utils/permission_constants.py` 中配置 `route_path`、`icon`、`meta.group` 后执行 `uv run python scripts/permission_init.py --force-recreate`；
1. 前端在 `src/routes/_authenticated/` 下新增对应的路由文件（如 `system/account.tsx`），并在 `ICON_MAP` 补充对应 Lucide 图标即可生效；
1. 生产环境采用 Nginx 同域反代前端 `dist` 静态产物与 `/api/` 接口，后端容器部署见[部署指南](/advanced/engineering/deployment-guide)。

## 常见问题

### 1. 侧边栏点击菜单跳转到 404

`shadcn-admin` 使用 TanStack Router 文件路由，需确保 `permission_constants.py` 中配置的 `route_path`（如 `/system/account`）在 `src/routes/_authenticated/` 下存在对应路由文件。

### 2. 侧边栏图标显示为默认文件夹

检查 `ICON_MAP` 是否注册了后端返回的 `icon` 字符串（如 `lucide:users`），新增图标时从 `lucide-react` 引入并登记即可。

### 3. 刷新页面后权限状态丢失

确保在 `_authenticated/route.tsx` 或全局 `AppSidebar` 挂载时，通过 TanStack Query 自动拉取 `GET /api/permissions/user/detailed` 并回填 `navGroups` 与 `permissionCodes`。

## 下一步

- 后端权限模型详解：[权限系统](/advanced/permission)
- 对接其他主流前端：[Vben Admin](/practice/vben-admin)、[Pure Admin](/practice/pure-admin)、[Arco Design Pro](/practice/arco-admin)
- 用 AI 加速前后端联调：[Skill](/advanced/engineering/skill)、[MCP](/advanced/engineering/mcp)
