#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User DTO models
"""

from pydantic import BaseModel, ConfigDict, Field


class UserDTO(BaseModel):
    """User data transfer object."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: int = Field(title="用户id")
    name: str = Field(title="用户名")
