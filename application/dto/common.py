#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : common.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Shared application-layer response envelope and file DTOs
"""

import math
from typing import Any

from pydantic import BaseModel, Field, model_validator


class FileResponse(BaseModel):
    """File metadata DTO."""

    file_name: str = Field(title="文件名称")
    file_path: str = Field(title="文件路径")
    extra_info: str | None = Field(title="文件附加信息", default=None)


class LabelTypeResponse(BaseModel):
    """Label type DTO."""

    code: int = Field(title="标签类型编码")
    name: str = Field(title="标签类型名称")


class BaseResponseModel(BaseModel):
    """Base scalar result DTO."""

    result: Any = Field(title="结果")


class ResponseModel(BaseModel):
    """Standard single-object response envelope."""

    code: int = Field(default=200, title="状态码")
    message: str = Field(default="success", title="状态信息")
    data: dict = Field(default_factory=dict, title="返回数据")


class ResponseListModel(BaseModel):
    """Standard list response envelope."""

    code: int = Field(default=200, title="状态码")
    message: str = Field(default="success", title="状态信息")
    data: list = Field(default_factory=list, title="返回数据列表")


class PagedDataModel(BaseModel):
    """Paginated data payload model."""

    total: int = Field(default=0, title="总记录数")
    page: int = Field(default=1, title="当前页码")
    page_size: int = Field(default=10, title="每页记录数", gt=0)
    items: list = Field(default_factory=list, title="返回数据")
    pages: int = Field(default=0, title="总页数")

    @model_validator(mode="after")
    def compute_pages(self) -> "PagedDataModel":
        """Compute total page count from total items and page size."""
        if self.total and self.page_size:
            self.pages = math.ceil(self.total / self.page_size)
        else:
            self.pages = 0
        return self


class PaginationResponseModel(BaseModel):
    """Paginated response envelope."""

    code: int = Field(default=200, title="状态码")
    message: str = Field(default="success", title="状态信息")
    data: PagedDataModel = Field(default_factory=PagedDataModel, title="返回数据")
