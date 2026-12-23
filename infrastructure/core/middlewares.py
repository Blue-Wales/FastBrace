#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : middlewares.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : HTTP middlewares (request logging, async JWT auth, CORS, GZip)
"""

import time
import uuid
from typing import ClassVar

from fastapi import FastAPI, Request
from loguru import logger
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import Response

from infrastructure.core.enum_var import ErrorCode
from infrastructure.core.error_handler import (
    AuthorizationError,
    build_error_response,
    resolve_locale,
)
from infrastructure.core.settings import app_settings
from infrastructure.utils.cache import get_async_redis_connection
from infrastructure.utils.context import set_user_context
from infrastructure.utils.oauth2_tools import verify_token, verify_token_async
from infrastructure.utils.request_utils import get_client_ip


class RequestLogMiddleWare(BaseHTTPMiddleware):
    """Request logging and trace ID middleware."""

    EXCLUDE_LOG_PREFIXES: ClassVar[set[str]] = {"/health"}

    async def dispatch(self, request, call_next):
        """Process HTTP requests asynchronously, bind request_id to log context, and record latency."""
        start_time = time.time()
        request_id = uuid.uuid4().hex
        client_ip = get_client_ip(request)

        with logger.contextualize(request_id=request_id):
            response = await call_next(request)

            process_time = f"{(time.time() - start_time):.4f}s"
            response.headers["X-Request-Time"] = process_time
            response.headers["X-Request-Id"] = request_id
            response.headers["X-Client-IP"] = client_ip
            if not any(request.url.path.startswith(prefix) for prefix in self.EXCLUDE_LOG_PREFIXES):
                logger.debug(
                    f"{client_ip} - {request.method} {request.url} "
                    f"{response.status_code} {process_time}"
                )

        return response


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """Async JWT authentication middleware that parses tokens and populates request user context."""

    DEFAULT_EXCLUDE_PATHS: ClassVar[set[str]] = {
        "/",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/login",
        "/health",
        "/ping",
        "/security/public-key",
        "/refresh-token",
    }

    DEFAULT_EXCLUDE_PATH_PREFIXES: ClassVar[set[str]] = {
        "/docs",
        "/redoc",
        "/static",
        "/uploads",
        "/health",
    }

    def __init__(
        self,
        app,
        exclude_paths: set[str] | None = None,
        exclude_prefixes: set[str] | None = None,
    ):
        super().__init__(app)
        self.exclude_paths = set(self.DEFAULT_EXCLUDE_PATHS)
        self.exclude_path_prefixes = set(self.DEFAULT_EXCLUDE_PATH_PREFIXES)
        if exclude_paths:
            self.exclude_paths.update(exclude_paths)
        if exclude_prefixes:
            self.exclude_path_prefixes.update(exclude_prefixes)

    def _should_exclude_path(self, path: str) -> bool:
        """Return whether the given request path skips JWT authentication."""
        if path in self.exclude_paths:
            return True

        return any(path.startswith(prefix) for prefix in self.exclude_path_prefixes)

    async def dispatch(self, request: Request, call_next) -> Response:
        """Verify the JWT token asynchronously and populate the request user context."""
        set_user_context(request, None, False)

        if self._should_exclude_path(request.url.path):
            return await call_next(request)

        locale = resolve_locale(request)
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            missing_msg = (
                "Missing valid authentication token"
                if locale == "en-US"
                else "缺少有效的认证令牌"
            )
            return build_error_response(request, ErrorCode.authorization_error, missing_msg)

        token = auth_header.split(" ")[1]
        try:
            if hasattr(request.app.state, "redis_db") and request.app.state.redis_db is not None:
                redis_started_at = time.perf_counter()
                try:
                    async with get_async_redis_connection(request.app.state.redis_db) as client:
                        user_info = await verify_token_async(token, client)
                    redis_elapsed_ms = (time.perf_counter() - redis_started_at) * 1000
                    if redis_elapsed_ms > 300:
                        logger.warning(
                            f"High Redis token verification latency: {redis_elapsed_ms:.1f}ms, "
                            f"path={request.url.path}"
                        )
                except (RedisError, OSError, TimeoutError) as redis_err:
                    redis_elapsed_ms = (time.perf_counter() - redis_started_at) * 1000
                    logger.warning(
                        f"Redis unavailable, degrading to stateless JWT verification: "
                        f"{type(redis_err).__name__}: {redis_err}, "
                        f"elapsed={redis_elapsed_ms:.1f}ms, path={request.url.path}"
                    )
                    user_info = verify_token(token)
            else:
                user_info = verify_token(token)

            if not user_info:
                failed_msg = (
                    "Authentication token verification failed"
                    if locale == "en-US"
                    else "认证令牌验证失败"
                )
                return build_error_response(request, ErrorCode.authorization_error, failed_msg)

            set_user_context(request, user_info, True)
            logger.debug(f"Authenticated user: {user_info.get('user_name', 'Unknown')}")

        except AuthorizationError as e:
            logger.debug(f"Authentication failed: {e.message}")
            return build_error_response(
                request, ErrorCode.authorization_error, str(e.message), e.status_code
            )
        except Exception as e:
            logger.debug(f"Token verification failed: {e}")
            detail_msg = (
                f"Authentication token verification failed: {e!s}"
                if locale == "en-US"
                else f"认证令牌验证失败: {e!s}"
            )
            return build_error_response(request, ErrorCode.authorization_error, detail_msg)

        return await call_next(request)


def init_middlewares(app: FastAPI) -> None:
    """Register all HTTP middlewares on the FastAPI app."""
    app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)
    app.add_middleware(JWTAuthMiddleware, exclude_paths=set(app_settings.exclude_path))
    app.add_middleware(RequestLogMiddleWare)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
