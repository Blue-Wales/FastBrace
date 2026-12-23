#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User management endpoints
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

from api.dependencies import (
    get_file_repo,
    get_role_domain_service,
    get_role_repo,
    get_user_app_service,
    get_user_domain_service,
    get_user_repo,
)
from api.request_body.user_request import (
    CreateUserRequest,
    EditUserPasswordRequest,
    EditUserRequest,
    EditUserStatusRequest,
    GetUserNameListRequest,
    GetUsersRequest,
    UpdateCurrentUserRequest,
)
from api.response_body.json_response import BaseResponseModel
from api.response_model.user_res_model import (
    CurrentUserModel,
    UserInfoModel,
    UserItemModel,
    UserResModel,
)
from application.user_app import UserAppService
from domain.repo.interfaces.file import IFileRepository
from domain.repo.interfaces.role import IRoleRepository
from domain.repo.interfaces.user import IUserRepository
from domain.service.role_service import RoleService
from domain.service.user_service import UserService
from infrastructure.core.enum_var import PermissionLevel, Permissions
from infrastructure.core.permissions_limit import require_admin, require_permission
from infrastructure.utils.oauth2_tools import oauth2_scheme
from infrastructure.utils.response_model_generator import (
    generate_list_response_model,
    generate_paged_response_model,
    generate_response_model,
)


def parse_users_query(
    query: Annotated[GetUsersRequest, Query()],
) -> GetUsersRequest:
    """Parse paginated user list query parameters."""
    return query


def parse_user_choices_query(
    query: Annotated[GetUserNameListRequest, Query()],
) -> GetUserNameListRequest:
    """Parse user name choice query parameters."""
    return query


user_router = APIRouter()


@user_router.post(
    "",
    summary="新增用户",
    response_model=generate_response_model(BaseResponseModel, "add_user"),
    dependencies=[Depends(require_admin())],
)
async def add_user(
    request: CreateUserRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Create a new user."""

    result = await user_app_service.add_user(
        user_repo=user_repo,
        file_repo=file_repo,
        request_data=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.get(
    "",
    summary="获取用户列表",
    response_model=generate_paged_response_model(UserItemModel, "user_list"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ACCOUNT,
                required_permissions=[PermissionLevel.VIEW],
            )
        )
    ],
)
async def users_list(
    request: Annotated[GetUsersRequest, Depends(parse_users_query)],
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_domain_service: Annotated[UserService, Depends(get_user_domain_service)],
    role_domain_service: Annotated[RoleService, Depends(get_role_domain_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """List users with pagination and filters."""

    result = await user_app_service.get_users(
        user_repo=user_repo,
        role_repo=role_repo,
        user_domain_service=user_domain_service,
        role_domain_service=role_domain_service,
        name=request.name,
        mobile=request.mobile,
        role_ids=request.role_ids,
        status=request.status,
        page=request.page,
        page_size=request.page_size,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.get(
    "/me",
    summary="获取当前用户信息",
    response_model=generate_response_model(CurrentUserModel, "current_user"),
)
async def get_current_user(
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    role_domain_service: Annotated[RoleService, Depends(get_role_domain_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Get the authenticated user's profile and roles."""

    result = await user_app_service.get_current_user(
        role_domain_service=role_domain_service,
        user_repo=user_repo,
        role_repo=role_repo,
        file_repo=file_repo,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.post(
    "/me",
    summary="更新当前用户个人资料",
    response_model=generate_response_model(BaseResponseModel, "update_current_user"),
)
async def update_current_user(
    request: UpdateCurrentUserRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Update the authenticated user's own profile and avatar."""

    result = await user_app_service.update_current_user_profile(
        user_repo=user_repo,
        file_repo=file_repo,
        request_data=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.get(
    "/choices",
    summary="获取用户名称列表",
    response_model=generate_list_response_model(UserResModel, "user_name_list"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ACCOUNT,
                required_permissions=[PermissionLevel.VIEW],
            )
        )
    ],
)
async def user_name_list(
    request: Annotated[GetUserNameListRequest, Depends(parse_user_choices_query)],
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """Get user ID-name dropdown choices."""

    result = await user_app_service.get_user_name_list(
        user_repo=user_repo, name=request.name
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.get(
    "/{user_id}",
    summary="用户详细信息",
    response_model=generate_response_model(UserInfoModel, "user_info"),
    dependencies=[
        Depends(
            require_permission(
                permission_module=Permissions.ACCOUNT,
                required_permissions=[PermissionLevel.VIEW],
            )
        ),
        Depends(oauth2_scheme),
    ],
)
async def users_info(
    user_id: int,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    role_domain_service: Annotated[RoleService, Depends(get_role_domain_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Get detailed user profile by ID."""

    result = await user_app_service.get_user_info(
        role_domain_service=role_domain_service,
        user_repo=user_repo,
        role_repo=role_repo,
        file_repo=file_repo,
        user_id=user_id,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.post(
    "/{user_id}",
    summary="编辑用户",
    response_model=generate_response_model(BaseResponseModel, "edit_user"),
    dependencies=[Depends(require_admin())],
)
async def edit_user(
    user_id: int,
    request: EditUserRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Update an existing user."""

    result = await user_app_service.edit_user(
        user_id=user_id,
        user_repo=user_repo,
        file_repo=file_repo,
        request_data=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.delete(
    "/{user_id}",
    summary="删除用户",
    response_model=generate_response_model(BaseResponseModel, "delete_user"),
    dependencies=[Depends(require_admin())],
)
async def delete_user(
    user_id: int,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    file_repo: Annotated[IFileRepository, Depends(get_file_repo)],
):
    """Delete a user by ID."""

    result = await user_app_service.delete_user(
        user_id=user_id, user_repo=user_repo, file_repo=file_repo
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.post(
    "/me/password",
    summary="修改当前用户密码",
    response_model=generate_response_model(BaseResponseModel, "edit_user_password"),
)
async def edit_current_user_password(
    request: EditUserPasswordRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """Change the authenticated user's password."""

    result = await user_app_service.change_current_user_password(
        user_repo=user_repo,
        request_data=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.post(
    "/{user_id}/password",
    summary="修改用户密码",
    response_model=generate_response_model(BaseResponseModel, "edit_user_password"),
    dependencies=[Depends(require_admin())],
)
async def edit_user_password(
    user_id: int,
    request: EditUserPasswordRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """Change a specified user's password (admin)."""

    result = await user_app_service.change_user_password(
        user_id=user_id, user_repo=user_repo, request_data=request
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@user_router.post(
    "/batch/status",
    summary="批量修改用户状态",
    response_model=generate_response_model(BaseResponseModel, "edit_user_status"),
    dependencies=[Depends(require_admin())],
)
async def edit_user_status(
    request: EditUserStatusRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """Batch enable or disable users."""

    result = await user_app_service.change_user_status(
        user_repo=user_repo,
        request_data=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)
