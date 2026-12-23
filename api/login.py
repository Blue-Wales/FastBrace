#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : login.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Authentication and session endpoints
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK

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
from infrastructure.core.container import application_factory, repository_factory
from infrastructure.utils.database import get_db
from infrastructure.utils.oauth2_tools import check_token, oauth2_scheme

login_router = APIRouter()


@login_router.post(
    "/login",
    summary="用户名密码登录",
    response_model=LoginTokenModel,
)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate with username and password."""

    user_app_service = application_factory.get_bean("user_app_service", db=db)

    user_repo = repository_factory.get_bean("user_repo", db=user_app_service.db)

    role_repo = repository_factory.get_bean("role_repo", db=user_app_service.db)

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
async def switch_role(request: RoleLoginRequest, db: Session = Depends(get_db)):
    """Switch the active role and issue a new access token."""

    user_app_service = application_factory.get_bean("user_app_service", db=db)

    user_repo = repository_factory.get_bean("user_repo", db=user_app_service.db)

    role_repo = repository_factory.get_bean("role_repo", db=user_app_service.db)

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
async def get_user_roles(username: str, db: Session = Depends(get_db)):
    """List role IDs assigned to a username."""

    user_app_service = application_factory.get_bean("user_app_service", db=db)

    user_repo = repository_factory.get_bean("user_repo", db=user_app_service.db)

    roles = await user_app_service.get_user_roles(username=username, user_repo=user_repo)

    result = {"code": 200, "roles": roles}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.post(
    "/refresh-token",
    summary="刷新token",
    response_model=AccessTokenModel,
)
async def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Refresh the access token using a refresh token."""

    user_app_service = application_factory.get_bean("user_app_service", db=db)

    access_token, expires_in = await user_app_service.refresh_token(request.refresh_token)

    result = {"code": 200, "access_token": access_token, "expires_in": expires_in}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.post(
    "/logout",
    summary="退出登录",
    response_model=LogoutModel,
    dependencies=[Depends(oauth2_scheme)],
)
async def logout(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Revoke current access and refresh tokens."""

    user_app_service = application_factory.get_bean("user_app_service", db=db)

    await user_app_service.logout(request.refresh_token)

    result = {"code": 200, "message": "退出登录成功"}

    return JSONResponse(status_code=HTTP_200_OK, content=result)


@login_router.get(
    "/current-role",
    summary="获取当前用户角色",
    response_model=CurrentRoleModel,
    dependencies=[Depends(check_token)],
)
async def get_current_role(db: Session = Depends(get_db)):
    """Get the currently active role for the authenticated user."""

    role_app_service = application_factory.get_bean("role_app_service", db=db)

    role_repo = repository_factory.get_bean("role_repo", db=role_app_service.db)

    result = await role_app_service.get_current_role(role_repo=role_repo)

    return JSONResponse(status_code=HTTP_200_OK, content=result)
