#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file_app.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async file application service
"""

from typing import Any

import anyio

from application.base import BaseApplicationService
from application.dto.common import ResponseModel
from infrastructure.core.container import application_factory
from infrastructure.core.enum_var import BeanScope, FileType
from infrastructure.core.error_handler import NotFoundError
from infrastructure.utils import oss_file_tools


@application_factory.autowire("file_app_service", scope=BeanScope.PROTOTYPE.value)
class FileApplicationService(BaseApplicationService):
    """Application service for file operations."""

    async def upload_file(self, file_obj: Any, file_type: str):
        """Upload a file to object storage without blocking the event loop."""
        file_name = file_obj.filename
        file_size = file_obj.size
        if file_type in FileType.__members__:
            resolved_type = FileType[file_type].value
        else:
            raise NotFoundError(f"{file_type} 文件类型不在规定范围内")
        content = await file_obj.read()

        if file_obj.content_type in ["video/quicktime", "video/mp4"]:
            result = await anyio.to_thread.run_sync(
                oss_file_tools.upload_video,
                content,
                file_name,
                file_size,
                resolved_type,
            )
        else:
            result = await anyio.to_thread.run_sync(
                oss_file_tools.upload_file,
                content,
                file_name,
                file_size,
                resolved_type,
            )

        data = ResponseModel(data={"file_name": file_name, "file_path": result})
        return data.model_dump()
