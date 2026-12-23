#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : common_res_model.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Common response models
"""

from pydantic import BaseModel, Field


class CommonItemResModel(BaseModel):
    """Common item response model."""

    code: int = Field(title="类型编码")
    name: str = Field(title="类型名称")


class FileResModel(BaseModel):
    """File info response model."""

    file_name: str = Field(title="文件名称")
    file_path: str = Field(title="文件路径")


class LabelTypeResModel(BaseModel):
    """Label type response model."""

    code: int = Field(title="标签类型编码")
    name: str = Field(title="标签类型名称")
