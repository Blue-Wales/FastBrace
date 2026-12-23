#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : middlewares.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : HTTP middlewares (request logging, JWT auth, CORS, GZip)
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
from starlette.responses import JSONResponse, Response

from infrastructure.core.enum_var import ErrorCode
from infrastructure.core.error_handler import AuthorizationError
from infrastructure.core.settings import app_settings
from infrastructure.utils.cache import get_redis_connection
from infrastructure.utils.context import set_user_context
from infrastructure.utils.oauth2_tools import verify_token
from infrastructure.utils.request_utils import get_client_ip


class RequestLogMiddleWare(BaseHTTPMiddleware):
    """Request logging and trace ID middleware."""

    EXCLUDE_LOG_PREFIXES: ClassVar[set[str]] = {"/health"}

    async def dispatch(self, request, call_next):
        """Process HTTP requests asynchronously, bind request_id to log context, and record latency."""
        start_time = time.time()
        request_id = uuid.uuid4().hex
        client_ip = get_client_ip(request)

        # Bind request-scoped request_id to Loguru context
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
    """JWT authentication middleware that parses tokens and populates request user context."""

    # Default public paths excluded from JWT authentication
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

    # Default public path prefixes excluded from JWT authentication
    DEFAULT_EXCLUDE_PATH_PREFIXES: ClassVar[set[str]] = {"/docs", "/redoc", "/static", "/health"}

    def __init__(
        self,
        app,
        exclude_paths: set[str] | None = None,
        exclude_prefixes: set[str] | None = None,
    ):
        super().__init__(app)
        # Copy defaults per instance to avoid mutating class-level sets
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
        """Verify the JWT token and populate the request user context."""
        set_user_context(request, None, False)

        if self._should_exclude_path(request.url.path):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=200,
                content={
                    "code": ErrorCode.authorization_error.value,
                    "error": "凭证失忆了，请重新证明您是您",
                    "error_message": "缺少有效的认证令牌",
                },
            )

        token = auth_header.split(" ")[1]
        try:
            # Verify against Redis revocation state; gracefully degrade to stateless JWT check if unreachable
            redis_client = None
            if hasattr(request.app.state, "redis_db"):
                redis_started_at = time.perf_counter()
                try:
                    with get_redis_connection(request.app.state.redis_db) as client:
                        redis_client = client
                        user_info = verify_token(token, redis_client)
                    redis_elapsed_ms = (time.perf_counter() - redis_started_at) * 1000
                    if redis_elapsed_ms > 300:
                        logger.warning(
                            f"Redis token校验耗时较高：{redis_elapsed_ms:.1f}ms，"
                            f"path={request.url.path}"
                        )
                except (RedisError, OSError, TimeoutError) as redis_err:
                    redis_elapsed_ms = (time.perf_counter() - redis_started_at) * 1000
                    logger.warning(
                        f"Redis 连接异常，降级为无 Redis token 验证："
                        f"{type(redis_err).__name__}: {redis_err}，"
                        f"elapsed={redis_elapsed_ms:.1f}ms，path={request.url.path}"
                    )
                    user_info = verify_token(token)
            else:
                user_info = verify_token(token)

            if not user_info:
                return JSONResponse(
                    status_code=200,
                    content={
                        "code": ErrorCode.authorization_error.value,
                        "error": "凭证失忆了，请重新证明您是您",
                        "error_message": "认证令牌验证失败",
                    },
                )

            set_user_context(request, user_info, True)
            logger.debug(f"用户 {user_info.get('user_name', 'Unknown')} 认证成功")

        except AuthorizationError as e:
            logger.debug(f"认证失败: {e.message}")
            return JSONResponse(
                status_code=200,
                content={
                    "code": ErrorCode.authorization_error.value,
                    "error": "凭证失忆了，请重新证明您是您",
                    "error_message": str(e.message),
                },
            )
        except Exception as e:
            logger.debug(f"Token验证失败: {e}")
            return JSONResponse(
                status_code=200,
                content={
                    "code": ErrorCode.authorization_error.value,
                    "error": "凭证失忆了，请重新证明您是您",
                    "error_message": f"认证令牌验证失败: {e!s}",
                },
            )

        return await call_next(request)


def init_middlewares(app: FastAPI) -> None:
    """Register all HTTP middlewares on the FastAPI app."""
    # GZip response compression
    app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)

    # JWT authentication middleware
    app.add_middleware(JWTAuthMiddleware, exclude_paths=set(app_settings.exclude_path))

    # Request logging middleware
    app.add_middleware(RequestLogMiddleWare)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
