#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : error_handler.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Framework exception hierarchy, bilingual error catalog, and HTTP response handlers
"""

from typing import Any

from fastapi import FastAPI
from starlette.requests import Request
from starlette.responses import JSONResponse

from infrastructure.core.enum_var import ErrorCode
from infrastructure.core.settings import app_settings

# =============================================================================
# Bilingual Error Catalog & Semantic HTTP Status Mapping
# =============================================================================

ERROR_CATALOG: dict[ErrorCode, dict[str, Any]] = {
    ErrorCode.internal_error: {
        "zh-CN": "服务器内部错误",
        "en-US": "Internal server error",
        "http_status": 500,
    },
    ErrorCode.file_upload_error: {
        "zh-CN": "文件上传失败",
        "en-US": "File upload failed",
        "http_status": 400,
    },
    ErrorCode.api_request_error: {
        "zh-CN": "外部接口请求失败",
        "en-US": "External API request failed",
        "http_status": 502,
    },
    ErrorCode.not_found_error: {
        "zh-CN": "请求的资源不存在",
        "en-US": "Resource not found",
        "http_status": 404,
    },
    ErrorCode.delete_error: {
        "zh-CN": "资源删除失败",
        "en-US": "Failed to delete resource",
        "http_status": 409,
    },
    ErrorCode.duplicate_entry_error: {
        "zh-CN": "数据已存在",
        "en-US": "Resource already exists",
        "http_status": 409,
    },
    ErrorCode.authorization_error: {
        "zh-CN": "身份认证失败，请重新登录",
        "en-US": "Authentication failed. Please sign in again",
        "http_status": 401,
    },
    ErrorCode.status_error: {
        "zh-CN": "当前资源状态不允许此操作",
        "en-US": "Invalid resource state",
        "http_status": 409,
    },
    ErrorCode.invalid_input_error: {
        "zh-CN": "请求参数不合法",
        "en-US": "Invalid input parameters",
        "http_status": 422,
    },
    ErrorCode.permission_denied_error: {
        "zh-CN": "权限不足，无法执行该操作",
        "en-US": "Permission denied",
        "http_status": 403,
    },
    ErrorCode.not_allowed_operation_error: {
        "zh-CN": "不允许执行该操作",
        "en-US": "Operation not allowed",
        "http_status": 405,
    },
}


def resolve_locale(request: Request | None) -> str:
    """Resolve response locale ('zh-CN' or 'en-US') from Accept-Language header."""
    if request is None:
        return app_settings.api.default_locale

    accept_language = (request.headers.get("accept-language") or "").lower()
    if not accept_language:
        return app_settings.api.default_locale

    for part in accept_language.split(","):
        lang = part.split(";")[0].strip()
        if lang.startswith("en"):
            return "en-US"
        if lang.startswith("zh"):
            return "zh-CN"

    return app_settings.api.default_locale


def build_error_response(
    request: Request | None,
    error_code: ErrorCode,
    error_message: str,
    status_code: int | None = None,
) -> JSONResponse:
    """Build a localized error JSONResponse respecting api.http_status_mode."""
    entry = ERROR_CATALOG.get(error_code, ERROR_CATALOG[ErrorCode.internal_error])
    locale = resolve_locale(request)
    localized_error = entry.get(locale, entry["en-US"])

    if app_settings.api.http_status_mode == "semantic_http":
        http_status = status_code if status_code and status_code != 200 else entry["http_status"]
    else:
        http_status = 200

    return JSONResponse(
        status_code=http_status,
        content={
            "code": error_code.value,
            "error": localized_error,
            "error_message": error_message,
        },
    )


# =============================================================================
# Base Exception
# =============================================================================


class FastBraceException(Exception):
    """Base exception class for FastBrace."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# =============================================================================
# Application Exceptions
# =============================================================================


class GlobalException(FastBraceException):
    """General application exception."""

    pass


class APIRequestError(FastBraceException):
    """External API request failure."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message, status_code)


class UploadFileError(FastBraceException):
    """File upload failure."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message, status_code)


# =============================================================================
# Resource Exceptions
# =============================================================================


class NotFoundError(FastBraceException):
    """Requested resource not found."""

    def __init__(self, message: str, status_code: int = 404):
        super().__init__(message, status_code)


class DeleteError(FastBraceException):
    """Resource deletion failure."""

    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message, status_code)


class DuplicateEntryError(FastBraceException):
    """Duplicate entry conflict."""

    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message, status_code)


# =============================================================================
# Authentication & Authorization Exceptions
# =============================================================================


class AuthorizationError(FastBraceException):
    """Authentication or authorization failure."""

    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message, status_code)


class PermissionDeniedError(FastBraceException):
    """Insufficient permissions."""

    def __init__(self, message: str, status_code: int = 403):
        super().__init__(message, status_code)


# =============================================================================
# Validation & State Exceptions
# =============================================================================


class InvalidInputError(FastBraceException):
    """Invalid input data."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message, status_code)


class StatusError(FastBraceException):
    """Invalid state transition."""

    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message, status_code)


class NotAllowedOperation(FastBraceException):
    """Operation not allowed."""

    def __init__(self, message: str, status_code: int = 405):
        super().__init__(message, status_code)


# =============================================================================
# Exception Handlers
# =============================================================================


async def global_exception_handler(request: Request, exc: FastBraceException):
    """Handle uncaught GlobalException instances."""
    return build_error_response(request, ErrorCode.internal_error, exc.message, exc.status_code)


async def upload_file_exception_handler(request: Request, exc: UploadFileError):
    """Handle UploadFileError instances."""
    return build_error_response(request, ErrorCode.file_upload_error, exc.message, exc.status_code)


async def api_request_exception_handler(request: Request, exc: APIRequestError):
    """Handle APIRequestError instances."""
    return build_error_response(request, ErrorCode.api_request_error, exc.message, exc.status_code)


async def not_found_exception_handler(request: Request, exc: NotFoundError):
    """Handle NotFoundError instances."""
    return build_error_response(request, ErrorCode.not_found_error, exc.message, exc.status_code)


async def delete_exception_handler(request: Request, exc: DeleteError):
    """Handle DeleteError instances."""
    return build_error_response(request, ErrorCode.delete_error, exc.message, exc.status_code)


async def duplicate_entry_exception_handler(request: Request, exc: DuplicateEntryError):
    """Handle DuplicateEntryError instances."""
    return build_error_response(
        request, ErrorCode.duplicate_entry_error, exc.message, exc.status_code
    )


async def authorization_exception_handler(request: Request, exc: AuthorizationError):
    """Handle AuthorizationError instances."""
    return build_error_response(
        request, ErrorCode.authorization_error, exc.message, exc.status_code
    )


async def status_exception_handler(request: Request, exc: StatusError):
    """Handle StatusError instances."""
    return build_error_response(request, ErrorCode.status_error, exc.message, exc.status_code)


async def invalid_input_exception_handler(request: Request, exc: InvalidInputError):
    """Handle InvalidInputError instances."""
    return build_error_response(
        request, ErrorCode.invalid_input_error, exc.message, exc.status_code
    )


async def permission_denied_exception_handler(request: Request, exc: PermissionDeniedError):
    """Handle PermissionDeniedError instances."""
    return build_error_response(
        request, ErrorCode.permission_denied_error, exc.message, exc.status_code
    )


async def not_allowed_operation_exception_handler(request: Request, exc: NotAllowedOperation):
    """Handle NotAllowedOperation instances."""
    return build_error_response(
        request, ErrorCode.not_allowed_operation_error, exc.message, exc.status_code
    )


def init_error_handler(app: FastAPI):
    """Register all exception handlers on the FastAPI app."""
    app.add_exception_handler(GlobalException, global_exception_handler)
    app.add_exception_handler(UploadFileError, upload_file_exception_handler)
    app.add_exception_handler(APIRequestError, api_request_exception_handler)
    app.add_exception_handler(NotFoundError, not_found_exception_handler)
    app.add_exception_handler(DeleteError, delete_exception_handler)
    app.add_exception_handler(DuplicateEntryError, duplicate_entry_exception_handler)
    app.add_exception_handler(AuthorizationError, authorization_exception_handler)
    app.add_exception_handler(StatusError, status_exception_handler)
    app.add_exception_handler(InvalidInputError, invalid_input_exception_handler)
    app.add_exception_handler(PermissionDeniedError, permission_denied_exception_handler)
    app.add_exception_handler(NotAllowedOperation, not_allowed_operation_exception_handler)
