#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_response.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission response schemas
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PermissionTreeNodeResponse(BaseModel):
    """Permission tree node response."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: int = Field(title="实体ID")
    name: str = Field(title="节点名称")
    code: str = Field(title="节点编码")
    description: str | None = Field(title="节点描述")
    resource_type: str = Field(title="资源类型")
    parent_id: int | None = Field(title="父节点ID")
    depth: int = Field(title="深度")
    level: int = Field(title="级别")
    route_path: str | None = Field(title="前端路由路径", default=None)
    route_name: str | None = Field(title="前端路由唯一名称", default=None)
    component: str | None = Field(title="前端组件路径或布局标识", default=None)
    redirect: str | None = Field(title="前端路由重定向路径", default=None)
    icon: str | None = Field(title="菜单图标", default=None)
    sort_order: int = Field(title="菜单排序权重", default=0)
    is_hidden: bool = Field(title="是否在菜单中隐藏", default=False)
    keep_alive: bool = Field(title="是否开启页面缓存", default=True)
    meta: dict[str, Any] | None = Field(title="前端路由扩展元数据", default=None)
    available_levels: list[int] = Field(title="可用的权限级别")
    selected_levels: list[int] = Field(title="已选择的权限级别")
    children: list["PermissionTreeNodeResponse"] | None = Field(
        title="子节点", default_factory=list
    )


class DetailedPermissionNodeResponse(BaseModel):
    """Detailed permission node response."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: int = Field(title="实体ID")
    name: str = Field(title="节点名称")
    code: str = Field(title="节点编码")
    description: str | None = Field(title="节点描述")
    resource_type: str = Field(title="资源类型")
    parent_id: int | None = Field(title="父节点ID")
    depth: int = Field(title="深度")
    level: int = Field(title="级别")
    route_path: str | None = Field(title="前端路由路径", default=None)
    route_name: str | None = Field(title="前端路由唯一名称", default=None)
    component: str | None = Field(title="前端组件路径或布局标识", default=None)
    redirect: str | None = Field(title="前端路由重定向路径", default=None)
    icon: str | None = Field(title="菜单图标", default=None)
    sort_order: int = Field(title="菜单排序权重", default=0)
    is_hidden: bool = Field(title="是否在菜单中隐藏", default=False)
    keep_alive: bool = Field(title="是否开启页面缓存", default=True)
    meta: dict[str, Any] | None = Field(title="前端路由扩展元数据", default=None)
    permission_level: int = Field(title="权限级别")
    # Module-level nodes use children
    children: list["DetailedPermissionNodeResponse"] | None = Field(
        title="子节点", default_factory=list
    )
    # Action-level nodes use action
    action: list["DetailedPermissionNodeResponse"] | None = Field(
        title="动作子节点", default_factory=list
    )


class PermissionSummaryResponse(BaseModel):
    """Permission summary response."""

    module_code: str = Field(title="模块代码")
    module_name: str = Field(title="模块名称")
    permissions: str = Field(title="权限描述")


class SavePermissionResponse(BaseModel):
    """Save permission response."""

    success: bool = Field(title="是否成功")
    message: str = Field(title="消息")
    role_id: int = Field(title="角色ID")


class ValidatePermissionResponse(BaseModel):
    """Validate permission response."""

    has_permission: bool = Field(title="是否有权限")
    module_code: str = Field(title="模块代码")
    required_level: int = Field(title="需要的权限级别")
    user_level: int = Field(title="用户权限级别")


class PermissionLevelInfo(BaseModel):
    """Permission level metadata."""

    level: int = Field(title="级别")
    name: str = Field(title="级别名称")
    description: str = Field(title="级别描述")


class PermissionSystemInfoResponse(BaseModel):
    """Permission system metadata response."""

    model_config = ConfigDict(from_attributes=True)

    permission_levels: list[PermissionLevelInfo] = Field(title="权限级别信息")
    module_count: int = Field(title="模块数量")
    action_count: int = Field(title="动作数量")
