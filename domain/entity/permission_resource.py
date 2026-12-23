#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_resource.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission resource domain entities
"""

from typing import Any, Optional

from pydantic import ConfigDict, Field

from domain.entity.base import Entity


class PermissionResourceEntity(Entity):
    """Permission resource entity."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(title="权限资源名称")
    code: str = Field(title="权限资源编码")
    description: str | None = Field(title="权限资源描述", default=None)
    resource_type: str = Field(title="权限资源类型")  # module/action
    parent_id: int | None = Field(title="父权限资源id", default=None)
    depth: int = Field(title="权限资源深度", default=1)
    level: int = Field(title="权限资源级别", default=1)
    route_path: str | None = Field(title="前端路由路径", default=None)
    route_name: str | None = Field(title="前端路由唯一名称", default=None)
    component: str | None = Field(title="前端组件路径或布局标识", default=None)
    redirect: str | None = Field(title="前端路由重定向路径", default=None)
    icon: str | None = Field(title="菜单图标", default=None)
    sort_order: int = Field(title="菜单排序权重", default=0)
    is_hidden: bool = Field(title="是否在菜单中隐藏", default=False)
    keep_alive: bool = Field(title="是否开启页面缓存", default=True)
    meta: dict[str, Any] | None = Field(title="前端路由扩展元数据", default=None)

    # Related entities
    children: list["PermissionResourceEntity"] | None = Field(
        title="子权限资源", default_factory=list
    )
    parent: Optional["PermissionResourceEntity"] = Field(title="父权限资源", default=None)


class PermissionTreeNode(Entity):
    """Permission tree node."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(title="节点名称")
    code: str = Field(title="节点编码")
    description: str | None = Field(title="节点描述", default=None)
    resource_type: str = Field(title="资源类型")
    parent_id: int | None = Field(title="父节点ID", default=None)
    depth: int = Field(title="深度", default=1)
    level: int = Field(title="级别", default=1)
    route_path: str | None = Field(title="前端路由路径", default=None)
    route_name: str | None = Field(title="前端路由唯一名称", default=None)
    component: str | None = Field(title="前端组件路径或布局标识", default=None)
    redirect: str | None = Field(title="前端路由重定向路径", default=None)
    icon: str | None = Field(title="菜单图标", default=None)
    sort_order: int = Field(title="菜单排序权重", default=0)
    is_hidden: bool = Field(title="是否在菜单中隐藏", default=False)
    keep_alive: bool = Field(title="是否开启页面缓存", default=True)
    meta: dict[str, Any] | None = Field(title="前端路由扩展元数据", default=None)

    # Permission levels
    available_levels: list[int] = Field(title="可用的权限级别", default_factory=list)
    selected_levels: list[int] = Field(title="已选择的权限级别", default_factory=list)

    # Child nodes
    children: list["PermissionTreeNode"] | None = Field(title="子节点", default_factory=list)


class DetailedPermissionNode(Entity):
    """Detailed permission node."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(title="节点名称")
    code: str = Field(title="节点编码")
    description: str | None = Field(title="节点描述", default=None)
    resource_type: str = Field(title="资源类型")
    parent_id: int | None = Field(title="父节点ID", default=None)
    depth: int = Field(title="深度", default=1)
    level: int = Field(title="级别", default=1)
    route_path: str | None = Field(title="前端路由路径", default=None)
    route_name: str | None = Field(title="前端路由唯一名称", default=None)
    component: str | None = Field(title="前端组件路径或布局标识", default=None)
    redirect: str | None = Field(title="前端路由重定向路径", default=None)
    icon: str | None = Field(title="菜单图标", default=None)
    sort_order: int = Field(title="菜单排序权重", default=0)
    is_hidden: bool = Field(title="是否在菜单中隐藏", default=False)
    keep_alive: bool = Field(title="是否开启页面缓存", default=True)
    meta: dict[str, Any] | None = Field(title="前端路由扩展元数据", default=None)

    # Permission status
    permission_level: int = Field(title="权限级别", default=0)

    # Child nodes: module-level nodes use `children`
    children: list["DetailedPermissionNode"] | None = Field(title="子节点", default_factory=list)
    # Action-level nodes use `action`
    action: list["DetailedPermissionNode"] | None = Field(title="动作子节点", default_factory=list)
