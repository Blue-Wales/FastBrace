#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role_request.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role request body models
"""

from pydantic import BaseModel, Field

from api.request_body.page_request import PageRequest


class CreateRole(BaseModel):
    """Request body for creating a role."""

    parent_root_id: int = Field(default=1, description="父角色id")
    code: str = Field(description="角色唯一编码")
    name: str = Field(description="角色名称")
    permissions: dict[str, list[int]] = Field(description="权限配置信息")


class UpdateRole(BaseModel):
    """Request body for updating a role."""

    entity_id: int = Field(description="角色id", alias="role_id")
    code: str = Field(description="角色唯一编码")
    name: str = Field(description="角色名称")
    permissions: dict[str, list[int]] = Field(description="权限配置信息")


class GetRoleUsersByPage(PageRequest):
    """Request body for paginated role users query."""

    role_id: int = Field(description="角色id")
    name: str | None = Field(description="用户名", default=None)
    mobile: str | None = Field(description="手机号", default=None)
    unregistered: bool = Field(default=False, description="是否为未注册用户")


class EditRoleUsers(BaseModel):
    """Request body for editing role user memberships."""

    role_id: int = Field(description="角色id")
    user_ids: list[int] = Field(description="用户id列表")
