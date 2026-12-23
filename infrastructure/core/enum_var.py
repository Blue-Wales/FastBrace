#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : enum_var.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Core framework enum definitions
"""

from enum import Enum

from infrastructure.utils.custom_enum import BaseCodeLabelEnum


class BeanScope(Enum):
    """Bean container lifecycle scopes."""

    SINGLETON = "singleton"

    PROTOTYPE = "prototype"


class ErrorCode(Enum):
    """Business error codes aligned with HTTP status code semantics."""

    internal_error = 500  # Internal server error

    file_upload_error = 415  # File upload failed

    api_request_error = 502  # External API request failed

    not_found_error = 404  # Resource not found

    delete_error = 409  # Deletion failed

    duplicate_entry_error = 422  # Duplicate entry

    authorization_error = 401  # Unauthorized

    status_error = 412  # Invalid status transition

    invalid_input_error = 400  # Invalid input

    permission_denied_error = 403  # Permission denied

    function_unable_error = 501  # Feature disabled or unavailable

    not_allowed_operation_error = 405  # Operation not allowed


class FileType(Enum):
    """File type codes."""

    personal_avatar = 1  # Avatar
    personal_photo = 2  # Photo
    personal_qr_code = 3  # QR code
    markdown_file = 19  # Markdown document


class Permissions(Enum):
    """Permission module identifiers."""

    DASHBOARD = "Dashboard"
    USER_MANAGE = "UserManage"

    ACCOUNT = "UserManage.Account"
    ROLE = "UserManage.Role"
    DEPARTMENT = "UserManage.Department"


class PermissionLevel(BaseCodeLabelEnum):
    """Permission action levels."""

    VIEW = (1, "查看")
    EDIT = (2, "操作")
    EXPORT = (3, "导出")


class LangCode(Enum):
    """Locale codes."""

    zh_CN = "zh_CN"
    en_US = "en_US"
