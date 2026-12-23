#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file_vo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : File value object
"""

from pydantic import BaseModel, ConfigDict, Field


class FileVO(BaseModel):
    """File attachment value object."""

    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)

    master_id: int | None = Field(description="资源id")
    file_path: str = Field(description="文件路径")
    file_name: str = Field(description="文件名称")
    file_type: int = Field(description="文件类型")
    extra_info: str | None = Field(description="文件附加信息", default=None)
