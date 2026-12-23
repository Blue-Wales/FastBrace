#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_res_model.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User response models
"""

from typing import Any

from pydantic import BaseModel, Field

from api.response_model.common_res_model import FileResModel


class UserItemModel(BaseModel):
    """User list item response model."""

    name: str = Field(title="用户名")
    nick_name: str | None = Field(title="昵称", default=None)
    mobile: str = Field(title="手机号")
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True)
    update_time: str | None = Field(title="修改时间", default=None)
    last_operator: str | None = Field(title="最后操作人", default=None)
    roles: list[str] = Field(title="角色名称列表")
    status: bool = Field(title="状态", default=True)


class UserRoleModel(BaseModel):
    """User role info response model."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True)
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    permissions: dict[str, Any] | None = Field(title="权限", default=None)


class UserInfoModel(BaseModel):
    """Detailed user info response model."""

    username: str = Field(title="用户名")
    name: str | None = Field(title="姓名", default=None)
    nick_name: str | None = Field(title="昵称", default=None)
    mobile: str | None = Field(title="手机号", default=None)
    email: str | None = Field(title="邮箱", default=None)
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    gender: int | None = Field(title="性别", default=None)
    personal_avatar: list[FileResModel] = Field(title="头像", default_factory=list)
    personal_qr_code: list[FileResModel] = Field(title="二维码", default_factory=list)
    personal_photo: list[FileResModel] = Field(title="缩略头像", default_factory=list)
    update_time: str | None = Field(title="修改时间", default=None)
    last_operator: str | None = Field(title="最后操作人", default=None)
    roles: list[UserRoleModel] = Field(title="角色id名称列表")
    status: bool = Field(title="状态", default=True)


class CurrentUserRoleModel(BaseModel):
    """Current user role info response model."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True, alias="entity_id")
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    permissions: dict = Field(title="权限")


class CurrentUserModel(BaseModel):
    """Current user info response model."""

    name: str | None = Field(title="用户名", default=None)
    nick_name: str | None = Field(title="昵称", default=None)
    mobile: str | None = Field(title="手机号", default=None)
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    personal_avatar: list[FileResModel] = Field(title="头像", default_factory=list)
    roles: list[CurrentUserRoleModel] = Field(title="角色列表")


class UserResModel(BaseModel):
    """User name choice response model."""

    user_id: str = Field(title="用户id")
    name: str = Field(title="用户名")


class LoginTokenModel(BaseModel):
    """Login token response model."""

    code: int = Field(title="状态码")
    access_token: str = Field(title="访问令牌")
    refresh_token: str = Field(title="刷新令牌")


class AccessTokenModel(BaseModel):
    """Access token response model."""

    code: int = Field(title="状态码")
    access_token: str = Field(title="访问令牌")
    expires_in: int = Field(title="过期时间")


class UserRolesModel(BaseModel):
    """User roles response model."""

    code: int = Field(title="状态码")
    roles: list[int] = Field(title="角色id列表")


class LogoutModel(BaseModel):
    """Logout response model."""

    code: int = Field(title="状态码")
    message: str = Field(title="提示信息")


class CurrentRoleModel(BaseModel):
    """Current role response model."""

    code: int = Field(title="状态码")
    role_id: str = Field(title="角色ID")
    role_name: str = Field(title="角色名称")
    permissions: dict | None = Field(title="权限配置", default=None)
