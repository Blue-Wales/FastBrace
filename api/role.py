#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role management endpoints
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

from api.dependencies import (
    get_role_app_service,
    get_role_domain_service,
    get_role_repo,
    get_user_domain_service,
    get_user_repo,
)
from api.request_body.role_request import (
    CreateRole,
    EditRoleUsers,
    GetRoleUsersByPage,
    UpdateRole,
)
from api.response_body.json_response import BaseResponseModel
from api.response_model.role_res_model import (
    RoleInfoModel,
    RoleTreeModel,
    RoleUsersItemModel,
)
from application.role_app import RoleApplicationService
from domain.repo.interfaces.role import IRoleRepository
from domain.repo.interfaces.user import IUserRepository
from domain.service.role_service import RoleService
from domain.service.user_service import UserService
from infrastructure.core.enum_var import PermissionLevel, Permissions
from infrastructure.core.permissions_limit import (
    require_admin,
    require_permission,
)
from infrastructure.utils.response_model_generator import (
    generate_paged_response_model,
    generate_response_model,
)


def parse_role_id(role_id: int = Query(..., description="角色 ID / Role ID")) -> int:
    """Parse role_id query parameter."""
    return role_id


role_router = APIRouter()


@role_router.post(
    "/add",
    summary="添加角色",
    response_model=generate_response_model(BaseResponseModel, "role_add"),
    dependencies=[Depends(require_admin())],
)
async def add_role(
    request: CreateRole,
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Create a new role."""

    result = await app_service.create_role(role_data=request, role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.get(
    "/tree",
    summary="获取角色树",
    response_model=generate_response_model(RoleTreeModel, "role_tree"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ROLE,
                required_permissions=[PermissionLevel.VIEW],
            )
        )
    ],
)
async def get_role_tree(
    role_id: Annotated[int, Depends(parse_role_id)],
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Get the hierarchical role tree."""

    result = await app_service.get_role_tree(role_id=role_id, role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.post(
    "/edit",
    summary="编辑角色",
    response_model=generate_response_model(BaseResponseModel, "role_edit"),
    dependencies=[Depends(require_admin())],
)
async def edit_role(
    request: UpdateRole,
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Update role attributes."""

    result = await app_service.update_role(role_data=request, role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.post(
    "/user_list",
    summary="获取角色相关用户列表",
    response_model=generate_paged_response_model(RoleUsersItemModel, "role_users_list"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ROLE,
                required_permissions=[PermissionLevel.VIEW],
            )
        )
    ],
)
async def get_role_user_list(
    request: GetRoleUsersByPage,
    role_app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_domain_service: Annotated[RoleService, Depends(get_role_domain_service)],
    user_domain_service: Annotated[UserService, Depends(get_user_domain_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """List users associated with (or unassigned to) a role."""

    result = await role_app_service.get_role_user_list(
        role_domain_service=role_domain_service,
        user_domain_service=user_domain_service,
        role_repo=role_repo,
        user_repo=user_repo,
        role_id=request.role_id,
        name=request.name,
        mobile=request.mobile,
        unregistered=request.unregistered,
        page=request.page,
        page_size=request.page_size,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.get(
    "/info",
    summary="获取角色信息",
    response_model=generate_response_model(RoleInfoModel, name="role_info"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ROLE,
                required_permissions=[PermissionLevel.VIEW],
            )
        )
    ],
)
async def get_role_info(
    role_id: Annotated[int, Depends(parse_role_id)],
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Get role details by ID."""

    result = await app_service.get_role(role_id=role_id, role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.delete(
    "/delete",
    summary="删除角色",
    response_model=generate_response_model(BaseResponseModel, "role_delete"),
    dependencies=[Depends(require_admin())],
)
async def delete_role(
    role_id: Annotated[int, Depends(parse_role_id)],
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Delete a role by ID."""

    result = await app_service.delete_role(role_id=role_id, role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.post(
    "/add_users",
    summary="添加用户到角色",
    response_model=generate_response_model(BaseResponseModel, "role_add_users"),
    dependencies=[Depends(require_admin())],
)
async def add_users_to_role(
    request: EditRoleUsers,
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Assign users to a role."""

    result = await app_service.add_users_to_role(
        role_id=request.role_id,
        user_ids=request.user_ids,
        role_repo=role_repo,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@role_router.delete(
    "/delete_users",
    summary="从角色中删除用户",
    response_model=generate_response_model(BaseResponseModel, "role_delete_users"),
    dependencies=[Depends(require_admin())],
)
async def delete_users_from_role(
    request: EditRoleUsers,
    app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Remove users from a role."""

    result = await app_service.remove_users_from_role(
        role_id=request.role_id,
        user_ids=request.user_ids,
        role_repo=role_repo,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)
