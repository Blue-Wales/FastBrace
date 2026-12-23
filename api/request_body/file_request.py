#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file_request.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : File request body models
"""

from fastapi import UploadFile
from pydantic import BaseModel, Field


class UploadFileRequest(BaseModel):
    """Request body for uploading a file."""

    file: UploadFile = Field(title="文件")
    file_type: str = Field(title="文件类型")


class FileRequest(BaseModel):
    """Request body for file metadata."""

    file_name: str = Field(title="文件名称")
    file_path: str = Field(title="文件路径")
    extra_info: str | None = Field(title="附加信息", default=None)
