#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_vo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User value objects
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserSummaryVO(BaseModel):
    """User summary value object."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: int = Field(title="用户id")
    name: str = Field(title="用户名")


class UserMobileVO(UserSummaryVO):
    """User mobile value object."""

    mobile: str = Field(title="手机号")


class UserInfoVO(BaseModel):
    """User basic info value object."""

    model_config = ConfigDict(from_attributes=True)

    user_id: str = Field(title="用户id", coerce_numbers_to_str=True, alias="entity_id")
    name: str = Field(title="姓名")
    gender: int | None = Field(title="性别(2：女，1：男, 0: 未定义)")
    nick_name: str | None = Field(title="昵称")
    personal_avatar: list[dict[str, Any]] | None = Field(title="头像", default_factory=list)
    personal_photo: list[dict[str, Any]] | None = Field(title="个人照片", default_factory=list)
    personal_qr_code: list[dict[str, Any]] | None = Field(title="二维码", default_factory=list)



