#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_response.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User response body models
"""

from pydantic import BaseModel, Field, field_validator

from api.response_body.common_response import FileResponse


class UserItemResponse(BaseModel):
    """User list item response body."""

    name: str = Field(title="用户名")
    nick_name: str | None = Field(title="昵称", default=None)
    mobile: str = Field(title="手机号")
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    update_time: str | None = Field(title="修改时间", default=None)
    last_operator: str | None = Field(title="最后操作人", default=None)
    roles: list[str] = Field(title="角色名称列表")
    status: bool = Field(title="状态", default=True)

    @field_validator("roles", mode="before")
    @classmethod
    def roles_validator(cls, value):
        """Convert role entity dicts to a list of role names."""
        return [role.get("name") for role in value]


    @field_validator("update_time", mode="before")
    @classmethod
    def update_time_validator(cls, value):
        """Format datetime as YYYY-MM-DD HH:MM:SS string."""
        if value is not None:
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return None


class UserRoleInfo(BaseModel):
    """User role info response body."""

    role_id: int = Field(title="角色ID", coerce_numbers_to_str=True, alias="entity_id")
    code: str = Field(title="角色唯一编码")
    name: str = Field(title="角色名称")
    permissions: dict = Field(title="权限")


class UserExtraInfoResponse(BaseModel):
    """Detailed user info response body."""

    username: str = Field(title="用户名")
    name: str | None = Field(title="用户名")
    nick_name: str | None = Field(title="昵称")
    mobile: str | None = Field(title="手机号")
    email: str | None = Field(title="邮箱")
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    gender: int | None = Field(title="性别")
    personal_avatar: list[FileResponse] | None = Field(title="个人头像", default_factory=list)
    personal_qr_code: list[FileResponse] | None = Field(title="个人二维码", default_factory=list)
    personal_photo: list[FileResponse] | None = Field(title="缩略头像", default_factory=list)
    update_time: str | None = Field(title="修改时间", default=None)
    last_operator: str | None = Field(title="最后操作人", default=None)
    roles: list[UserRoleInfo] = Field(title="角色id名称列表")
    status: bool = Field(title="状态", default=True)

    @field_validator("update_time", mode="before")
    @classmethod
    def update_time_validator(cls, value):
        """Format datetime as YYYY-MM-DD HH:MM:SS string."""
        if value is not None:
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return None


class CurrentUserInfo(BaseModel):
    """Current user info response body."""

    name: str | None = Field(title="用户名")
    nick_name: str | None = Field(title="昵称")
    mobile: str | None = Field(title="手机号")
    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    personal_avatar: list[FileResponse] | None = Field(title="头像", default_factory=list)
    roles: list[UserRoleInfo] = Field(title="角色列表")


class UserResponse(BaseModel):
    """Basic user info response body."""

    user_id: int = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    name: str = Field(title="用户名")
