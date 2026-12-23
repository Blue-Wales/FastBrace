#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Application-layer role DTOs
"""

from pydantic import BaseModel, Field


class RoleInfoResponse(BaseModel):
    """Role details DTO."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True, alias="entity_id")
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    permissions: dict = Field(title="权限配置信息")


class RoleTreeResponse(BaseModel):
    """Hierarchical role tree DTO."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True, alias="entity_id")
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    child_role: list["RoleTreeResponse"] | None = Field(title="子角色", default_factory=list)


RoleTreeResponse.model_rebuild()
