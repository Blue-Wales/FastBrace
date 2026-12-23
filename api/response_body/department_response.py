#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : department_response.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Department response schemas
"""

from pydantic import BaseModel, ConfigDict, Field


class DepartmentInfoResponse(BaseModel):
    """Department info response."""

    model_config = ConfigDict(populate_by_name=True)

    dept_id: int = Field(title="部门ID", coerce_numbers_to_str=True, alias="entity_id")
    name: str = Field(title="部门名称")


class UpdateDepartmentResponse(DepartmentInfoResponse):
    """Response body for updating a department."""

    pass


class CreateDepartmentResponse(DepartmentInfoResponse):
    """Response body for creating a department."""

    pass


class DepartmentTreeResponse(BaseModel):
    """Department tree response."""

    model_config = ConfigDict(populate_by_name=True)

    dept_id: int = Field(title="部门ID", coerce_numbers_to_str=True, alias="entity_id")
    name: str = Field(title="部门名称")
    children: list["DepartmentTreeResponse"] = Field(default_factory=list, title="子部门")


# Resolve self-referential forward reference
DepartmentTreeResponse.model_rebuild()


class DepartmentUserResponse(BaseModel):
    """Department user response body."""

    user_id: str = Field(title="用户ID")
    name: str = Field(title="用户名")
    mobile: str = Field(title="手机号")
    email: str = Field(title="邮箱")
    avatar: str = Field(title="头像")
    status: int = Field(title="状态")
    is_leader: int = Field(title="是否部门负责人")
