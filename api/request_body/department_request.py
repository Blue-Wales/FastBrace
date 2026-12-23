#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : department_request.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Department request body models
"""

from pydantic import BaseModel, Field

from api.request_body.page_request import PageRequest


class CreateDepartment(BaseModel):
    """Request body for creating a department."""

    name: str = Field(..., description="部门名称")
    parent_id: int = Field(0, description="父部门ID，0表示根部门")


class UpdateDepartment(BaseModel):
    """Request body for updating a department."""

    name: str | None = Field(None, description="部门名称")


class GetDepartmentUsers(PageRequest):
    """Request body for listing department users."""

    dept_id: int = Field(..., description="部门ID")
    name: str | None = Field(None, description="用户名，用于筛选")
    mobile: str | None = Field(None, description="手机号，用于筛选")


class EditDepartmentUsers(BaseModel):
    """Request body for editing department user memberships."""

    user_ids: list[int] = Field(..., description="用户ID列表")
