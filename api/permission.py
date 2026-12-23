#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission tree and validation endpoints
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

from api.dependencies import (
    get_permission_app_service,
    get_permission_repo,
    get_permission_service,
)
from api.request_body.permission_request import (
    SaveRolePermissionsRequest,
    ValidatePermissionRequest,
)
from api.response_body.permission_response import (
    DetailedPermissionNodeResponse,
    PermissionSystemInfoResponse,
    PermissionTreeNodeResponse,
    SavePermissionResponse,
    ValidatePermissionResponse,
)
from application.permission_app import PermissionApplicationService
from domain.repo.interfaces.permission_resource import IPermissionResourceRepository
from domain.service.interfaces.permission import IPermissionService
from infrastructure.utils.oauth2_tools import oauth2_scheme
from infrastructure.utils.response_model_generator import generate_response_model

permission_router = APIRouter()


@permission_router.get(
    "/tree",
    summary="获取权限树",
    response_model=generate_response_model(list[PermissionTreeNodeResponse], "permission_tree"),
)
async def get_permission_tree(
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Get the full module permission tree."""

    result = await permission_app_service.get_permission_tree(permission_service=permission_service)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.get(
    "/role/{role_id}",
    summary="获取角色权限树",
    response_model=generate_response_model(
        list[PermissionTreeNodeResponse], "role_permission_tree"
    ),
)
async def get_role_permission_tree(
    role_id: int,
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Get the permission tree with selections for a role."""

    result = await permission_app_service.get_role_permission_tree(
        role_id=role_id, permission_service=permission_service
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.post(
    "/role/save",
    summary="保存角色权限",
    response_model=generate_response_model(SavePermissionResponse, "save_permission_result"),
)
async def save_role_permissions(
    request: SaveRolePermissionsRequest,
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Save permission assignments for a role."""

    result = await permission_app_service.save_role_permissions(
        role_id=request.role_id,
        permissions=request.permissions,
        permission_service=permission_service,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.get(
    "/role/{role_id}/detailed",
    summary="获取角色细粒度权限",
    response_model=generate_response_model(
        list[DetailedPermissionNodeResponse], "detailed_permissions"
    ),
)
async def get_role_detailed_permissions(
    role_id: int,
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Get detailed menu and action permissions for a role."""

    result = await permission_app_service.get_role_detailed_permissions(
        role_id=role_id, permission_service=permission_service
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.get(
    "/user/detailed",
    summary="获取当前用户细粒度权限",
    response_model=generate_response_model(
        list[DetailedPermissionNodeResponse], "user_detailed_permissions"
    ),
    dependencies=[Depends(oauth2_scheme)],
)
async def get_user_detailed_permissions(
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Get detailed menu and action permissions for the current user."""

    result = await permission_app_service.get_user_detailed_permissions(
        permission_service=permission_service
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.post(
    "/validate",
    summary="验证权限",
    response_model=generate_response_model(
        ValidatePermissionResponse, "validate_permission_result"
    ),
)
async def validate_permission(
    request: ValidatePermissionRequest,
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_service: Annotated[IPermissionService, Depends(get_permission_service)],
):
    """Validate whether user permissions satisfy a module and level."""

    result = await permission_app_service.validate_permission(
        user_permissions=request.user_permissions,
        module_code=request.module_code,
        required_level=request.required_level,
        permission_service=permission_service,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@permission_router.get(
    "/system/info",
    summary="获取权限系统信息",
    response_model=generate_response_model(PermissionSystemInfoResponse, "permission_system_info"),
)
async def get_permission_system_info(
    permission_app_service: Annotated[
        PermissionApplicationService, Depends(get_permission_app_service)
    ],
    permission_repo: Annotated[IPermissionResourceRepository, Depends(get_permission_repo)],
):
    """Get permission system metadata and counts."""

    result = await permission_app_service.get_permission_system_info(
        permission_repo=permission_repo
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)
