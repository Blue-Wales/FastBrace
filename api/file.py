#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : File upload & management endpoints
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Form
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

from api.dependencies import get_file_app_service
from api.request_body.file_request import UploadFileRequest
from api.response_model.common_res_model import FileResModel
from application.file_app import FileApplicationService
from infrastructure.utils.oauth2_tools import oauth2_scheme
from infrastructure.utils.response_model_generator import generate_response_model

file_router = APIRouter()


@file_router.post(
    "/upload",
    summary="上传文件",
    dependencies=[Depends(oauth2_scheme)],
    response_model=generate_response_model(FileResModel, "upload_file"),
)
async def upload_file(
    request: Annotated[UploadFileRequest, Form()],
    app_service: Annotated[FileApplicationService, Depends(get_file_app_service)],
):
    """Upload a file attachment."""

    result = await app_service.upload_file(file_obj=request.file, file_type=request.file_type)

    return JSONResponse(status_code=HTTP_200_OK, content=result)
