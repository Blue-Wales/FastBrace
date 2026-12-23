#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : login.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Authentication and session endpoints
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

from api.dependencies import (
    get_role_app_service,
    get_role_repo,
    get_user_app_service,
    get_user_repo,
)
from api.request_body.user_request import (
    LoginRequest,
    RefreshTokenRequest,
    RoleLoginRequest,
)
from api.response_model.user_res_model import (
    AccessTokenModel,
    CurrentRoleModel,
    LoginTokenModel,
    LogoutModel,
    UserRolesModel,
)
from application.role_app import RoleApplicationService
from application.user_app import UserAppService
from domain.repo.interfaces.role import IRoleRepository
from domain.repo.interfaces.user import IUserRepository
from infrastructure.utils.oauth2_tools import check_token, oauth2_scheme

login_router = APIRouter()


@login_router.post(
    "/login",
    summary="用户名密码登录",
    response_model=LoginTokenModel,
)
async def login(
    request: LoginRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Authenticate with username and password."""

    access_token, refresh_token = await user_app_service.login_with_role(
        username=request.username,
        password_hash=request.password,
        role_id=request.role_id,
        user_repo=user_repo,
        role_repo=role_repo,
    )

    result = {"code": 200, "access_token": access_token, "refresh_token": refresh_token}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.post(
    "/switch-role",
    summary="切换用户角色",
    response_model=AccessTokenModel,
    dependencies=[Depends(check_token)],
)
async def switch_role(
    request: RoleLoginRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Switch the active role and issue a new access token."""

    access_token, expires_in = await user_app_service.switch_user_role(
        new_role_id=request.role_id,
        user_repo=user_repo,
        role_repo=role_repo,
    )

    result = {"code": 200, "access_token": access_token, "expires_in": expires_in}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.get(
    "/users/{username}/roles",
    summary="获取用户角色列表",
    response_model=UserRolesModel,
)
async def get_user_roles(
    username: str,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
    user_repo: Annotated[IUserRepository, Depends(get_user_repo)],
):
    """List role IDs assigned to a username."""

    roles = await user_app_service.get_user_roles(username=username, user_repo=user_repo)

    result = {"code": 200, "roles": roles}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.post(
    "/refresh-token",
    summary="刷新token",
    response_model=AccessTokenModel,
)
async def refresh_token(
    request: RefreshTokenRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
):
    """Refresh the access token using a refresh token."""

    access_token, expires_in = await user_app_service.refresh_token(request.refresh_token)

    result = {"code": 200, "access_token": access_token, "expires_in": expires_in}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.post(
    "/logout",
    summary="退出登录",
    response_model=LogoutModel,
    dependencies=[Depends(oauth2_scheme)],
)
async def logout(
    request: RefreshTokenRequest,
    user_app_service: Annotated[UserAppService, Depends(get_user_app_service)],
):
    """Revoke current access and refresh tokens."""

    await user_app_service.logout(request.refresh_token)

    result = {"code": 200, "message": "退出登录成功"}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.get(
    "/current-role",
    summary="获取当前用户角色",
    response_model=CurrentRoleModel,
    dependencies=[Depends(check_token)],
)
async def get_current_role(
    role_app_service: Annotated[RoleApplicationService, Depends(get_role_app_service)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
):
    """Get the currently active role for the authenticated user."""

    result = await role_app_service.get_current_role(role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)
