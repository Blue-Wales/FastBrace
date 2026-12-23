#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : context.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from contextvars import ContextVar
from typing import Any

from fastapi import Depends, HTTPException, Request

_current_user_context_var: ContextVar[dict[str, Any] | None] = ContextVar(
    "current_user_context", default=None
)
_access_token_context_var: ContextVar[str | None] = ContextVar(
    "access_token_context", default=None
)


async def load_current_user_context(request: Request) -> None:
    """Store the current request's user info and access token in context vars for the application layer.

    Must be declared async: FastAPI runs synchronous dependencies in a thread pool,
    and ContextVar mutations inside a worker thread do not propagate back to the
    request's async task context, causing the application layer to miss the current
    user and role information.
    """
    _current_user_context_var.set(getattr(request.state, "user_info", None))
    auth_header = request.headers.get("Authorization", "")
    token = auth_header[7:] if auth_header.startswith("Bearer ") else None
    _access_token_context_var.set(token)


def get_current_token() -> str | None:
    """Get the access token for the current request."""
    return _access_token_context_var.get()


def set_user_context(
    request: Request,
    user_info: dict[str, Any] | None,
    is_authenticated: bool = False,
) -> None:
    """Set user context on request.state.

    :param request: FastAPI request object
    :param user_info: User information dictionary
    :param is_authenticated: Whether the user is authenticated
    """
    request.state.user_info = user_info
    request.state.is_authenticated = is_authenticated


def get_current_user(request: Request | None = None) -> dict[str, Any] | None:
    """Get the current user information.

    :param request: FastAPI request object; if None, reads from the current context var
    :return: User information dictionary, or None if unauthenticated
    """
    if request is None:
        return _current_user_context_var.get()

    return getattr(request.state, "user_info", None)


def get_current_user_id(request: Request | None = None) -> int | None:
    """Get the current user ID.

    :param request: FastAPI request object
    :return: User ID, or None if unauthenticated
    """
    user_info = get_current_user(request)
    if user_info:
        user_id = user_info.get("sub")
        return int(user_id) if user_id else None
    return None


def get_current_role_id(request: Request | None = None) -> int | None:
    """Get the current role ID.

    :param request: FastAPI request object
    :return: Role ID, or None if unauthenticated
    """
    user_info = get_current_user(request)
    return user_info.get("role_id") if user_info else None


def is_authenticated(request: Request | None = None) -> bool:
    """Check whether the user is authenticated.

    :param request: FastAPI request object
    :return: True if authenticated, False otherwise
    """
    if request is None:
        return False

    return getattr(request.state, "is_authenticated", False)


def get_user_permissions(request: Request | None = None) -> dict[str, list[int]]:
    """Get user permissions formatted for Permission expressions.

    :param request: FastAPI request object
    :return: Permission dict in the format {"module_name": [level_list]}
    """
    user_info = get_current_user(request)
    if not user_info:
        return {}

    permissions = user_info.get("permissions", {})
    formatted_permissions = {}

    for module, perms in permissions.items():
        if isinstance(perms, list):
            formatted_permissions[module] = perms
        elif isinstance(perms, int):
            # Convert a single integer into a list
            formatted_permissions[module] = [perms]
        else:
            formatted_permissions[module] = []

    return formatted_permissions


def has_permission(request: Request | None, permission: str, level: int = 1) -> bool:
    """Check whether the user has the specified permission.

    :param request: FastAPI request object
    :param permission: Permission name
    :param level: Permission level (1: read-only, 2: read-write)
    :return: True if permitted, False otherwise
    """
    permissions = get_user_permissions(request)
    user_level = permissions.get(permission, [])
    return level in user_level


def get_username(request: Request | None = None) -> str | None:
    """Get the current username.

    :param request: FastAPI request object
    :return: Username, or None if unavailable
    """
    user_info = get_current_user(request)
    return user_info.get("user_name") if user_info else None


def require_authentication(request: Request) -> dict[str, Any]:
    """Require the user to be authenticated or raise an exception.

    :param request: FastAPI request object
    :return: User information dictionary
    :raises HTTPException: If the user is not authenticated
    """
    user_info = get_current_user(request)
    if not user_info or not is_authenticated(request):
        raise HTTPException(status_code=401, detail="需要登录")
    return user_info


def clear_user_context(request: Request) -> None:
    """Clear user context from request.state.

    :param request: FastAPI request object
    """
    if hasattr(request.state, "user_info"):
        delattr(request.state, "user_info")
    if hasattr(request.state, "is_authenticated"):
        delattr(request.state, "is_authenticated")


def get_context_info(request: Request) -> dict[str, Any]:
    """Get current context information for debugging.

    :param request: FastAPI request object
    :return: Dictionary containing all context fields
    """
    return {
        "is_authenticated": is_authenticated(request),
        "user_info": get_current_user(request),
        "user_id": get_current_user_id(request),
        "role_id": get_current_role_id(request),
        "username": get_username(request),
        "permissions": get_user_permissions(request),
    }


def get_current_request() -> Request:
    """Dependency that provides the current request object.

    :return: Current request object
    """
    def _get_current_request(request: Request) -> Request:
        return request

    return Depends(_get_current_request)


def get_current_user_dependency() -> dict[str, Any] | None:
    """Dependency that provides the current user information.

    :return: Current user information dictionary
    """
    def _get_current_user(request: Request) -> dict[str, Any] | None:
        return get_current_user(request)

    return Depends(_get_current_user)


def get_current_user_id_dependency() -> int | None:
    """Dependency that provides the current user ID.

    :return: Current user ID
    """
    def _get_current_user_id(request: Request) -> int | None:
        return get_current_user_id(request)

    return Depends(_get_current_user_id)


def get_current_role_id_dependency() -> int | None:
    """Dependency that provides the current role ID.

    :return: Current role ID
    """
    def _get_current_role_id(request: Request) -> int | None:
        return get_current_role_id(request)

    return Depends(_get_current_role_id)


def get_user_permissions_dependency() -> dict[str, list[int]]:
    """Dependency that provides the current user's permissions.

    :return: User permissions dictionary
    """
    def _get_user_permissions(request: Request) -> dict[str, list[int]]:
        return get_user_permissions(request)

    return Depends(_get_user_permissions)


def require_authentication_dependency() -> dict[str, Any]:
    """Dependency that enforces user authentication.

    :return: User information dictionary
    :raises HTTPException: If the user is not authenticated
    """
    def _require_authentication(request: Request) -> dict[str, Any]:
        return require_authentication(request)

    return Depends(_require_authentication)


def is_authenticated_dependency() -> bool:
    """Dependency that checks whether the user is authenticated.

    :return: True if authenticated, False otherwise
    """
    def _is_authenticated(request: Request) -> bool:
        return is_authenticated(request)

    return Depends(_is_authenticated)
