#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : routers.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : API router registration
"""

from fastapi import FastAPI

from api.file import file_router
from api.health import health_router
from api.login import login_router
from api.permission import permission_router
from api.role import role_router
from api.security import security_router
from api.user import user_router
from infrastructure.core.settings import AppSettings


def init_router(app: FastAPI, app_settings: AppSettings):
    """Initialize and mount all API routers.

    JWT authentication is handled centrally by middleware rather than per-route.
    """
    # Health check endpoints (always available)
    app.include_router(health_router, tags=["健康检查"])

    # Security endpoints
    app.include_router(security_router, prefix="/security", tags=["安全"])

    # File management endpoints
    app.include_router(file_router, prefix="/file", tags=["文件"])

    # Authentication endpoints
    app.include_router(login_router, tags=["认证"])

    # User management endpoints
    app.include_router(user_router, prefix="/users", tags=["用户"])

    # Role management endpoints
    app.include_router(role_router, prefix="/role", tags=["角色"])

    # Permission management endpoints
    app.include_router(permission_router, prefix="/permissions", tags=["权限"])
