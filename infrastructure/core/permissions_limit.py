#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permissions_limit.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Route permission and role guard dependencies
"""

import typing as t

from fastapi import Request
from loguru import logger

from infrastructure.core.enum_var import PermissionLevel, Permissions
from infrastructure.core.error_handler import PermissionDeniedError
from infrastructure.models.role import ADMIN_ROLE_ID
from infrastructure.utils.context import (
    get_current_user,
    get_user_permissions,
    is_authenticated,
)
from infrastructure.utils.permission_checker import PermissionChecker


def require_permission(
    permission_module: Permissions | None = None,
    required_permissions: list[PermissionLevel] | None = None,
) -> t.Callable:
    """FastAPI dependency checking module-level functional permissions."""
    def _check_permission(request: Request) -> dict[str, t.Any]:
        # Retrieve current user info
        user_info = get_current_user(request)
        if not user_info or not is_authenticated(request):
            raise PermissionDeniedError("系统认证配置错误，请联系管理员")

        logger.debug(f"user_info: {user_info}")

        # Check functional permissions
        if permission_module is not None and required_permissions is not None:
            permissions = user_info.get("permissions", {})
            logger.debug(
                f"current user permissions: {permissions}, "
                f"checking module: {permission_module.value}, "
                f"required permissions: {required_permissions}"
            )

            # Get user's permission levels for this module
            user_module_permissions = permissions.get(permission_module.value, [])
            if not isinstance(user_module_permissions, list):
                user_module_permissions = []

            # Verify user holds all required_permissions
            missing_permissions = []
            for required_perm in required_permissions:
                if required_perm.value not in user_module_permissions:
                    missing_permissions.append(required_perm.value)

            if missing_permissions:
                perm_names = [PermissionLevel.get_name(perm) for perm in missing_permissions]
                raise PermissionDeniedError(
                    f"{permission_module.value}模块权限不足，缺少{', '.join(perm_names)}权限"
                )

        return user_info

    return _check_permission


def require_role(*role_ids: int) -> t.Callable:
    """FastAPI dependency checking active role IDs."""
    def _check_role(request: Request) -> dict[str, t.Any]:
        # Retrieve current user info
        user_info = get_current_user(request)
        if not user_info or not is_authenticated(request):
            raise PermissionDeniedError("系统认证配置错误，请联系管理员")

        # Check active role permission
        current_role_id = user_info.get("role_id")
        if current_role_id not in role_ids:
            raise PermissionDeniedError("角色权限不足")

        return user_info

    return _check_role


def require_admin() -> t.Callable:
    """FastAPI dependency requiring the super-admin role."""
    return require_role(ADMIN_ROLE_ID)


def require_permission_expression(permission_expression) -> t.Callable:
    """FastAPI dependency evaluating composite permission expressions."""
    def _check_permission_expression(request: Request) -> dict[str, t.Any]:
        # Verify user authentication
        user_info = get_current_user(request)
        if not user_info or not is_authenticated(request):
            raise PermissionDeniedError("系统认证配置错误，请联系管理员")

        logger.debug(f"用户信息: {user_info}")

        # Retrieve user permissions formatted for PermissionChecker
        formatted_permissions = get_user_permissions(request)
        logger.debug(f"格式化后的权限: {formatted_permissions}")
        logger.debug(f"检查权限表达式: {permission_expression}")

        if not PermissionChecker.check(permission_expression, formatted_permissions):
            required_modules = PermissionChecker.get_required_permissions(permission_expression)
            logger.warning(
                f"用户权限不足: 需要 {permission_expression}, 涉及模块: {required_modules}"
            )
            raise PermissionDeniedError(f"权限不足: 需要 {permission_expression}")

        logger.info(f"权限验证通过: {permission_expression}")
        return user_info

    return _check_permission_expression


# Combined permission and role guard
def require_permission_and_role(
    permission_module: Permissions | None = None,
    required_permissions: list[PermissionLevel] | None = None,
    role_ids: tuple[int, ...] | None = None,
) -> t.Callable:
    """FastAPI dependency checking both module permissions and active roles."""
    def _check_permission_and_role(request: Request) -> dict[str, t.Any]:
        # Retrieve current user info
        user_info = get_current_user(request)
        if not user_info or not is_authenticated(request):
            raise PermissionDeniedError("系统认证配置错误，请联系管理员")

        logger.debug(f"user_info: {user_info}")

        # Check active role permission
        if role_ids is not None:
            current_role_id = user_info.get("role_id")
            if current_role_id not in role_ids:
                raise PermissionDeniedError("角色权限不足")

        # Check functional permissions
        if permission_module is not None and required_permissions is not None:
            permissions = user_info.get("permissions", {})
            logger.debug(
                f"current user permissions: {permissions}, "
                f"checking module: {permission_module.value}, "
                f"required permissions: {required_permissions}"
            )

            # Get user's permission levels for this module
            user_module_permissions = permissions.get(permission_module.value, [])
            if not isinstance(user_module_permissions, list):
                user_module_permissions = []

            # Verify user holds all required_permissions
            missing_permissions = []
            for required_perm in required_permissions:
                if required_perm.value not in user_module_permissions:
                    missing_permissions.append(required_perm.value)

            if missing_permissions:
                perm_names = [PermissionLevel.get_name(perm) for perm in missing_permissions]
                raise PermissionDeniedError(
                    f"{permission_module.value}模块权限不足，缺少{', '.join(perm_names)}权限"
                )

        return user_info

    return _check_permission_and_role
