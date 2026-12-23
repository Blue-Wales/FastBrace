#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role_res_model.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role response models
"""

from datetime import datetime

from pydantic import BaseModel, Field


class RoleInfoModel(BaseModel):
    """Role info response model."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True)
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    permissions: dict = Field(title="权限配置信息")


class RoleUsersItemModel(BaseModel):
    """Role user list item response model."""

    name: str = Field(title="用户名")
    nick_name: str = Field(title="昵称")
    mobile: str = Field(title="手机号")
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True)
    modify_time: datetime = Field(title="修改时间")
    last_operator: str = Field(title="最后操作人")
    roles: list[str] = Field(title="角色名称列表")


class RoleTreeModel(BaseModel):
    """Role tree response model."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True)
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    child_role: list[dict] = Field(title="子角色")
