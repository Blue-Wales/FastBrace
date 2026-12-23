#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : oauth2_tools.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async and sync JWT verification and revocation helpers
"""

import time

import jwt
from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from loguru import logger
from redis.exceptions import RedisError

from infrastructure.core.error_handler import AuthorizationError
from infrastructure.core.settings import app_settings
from infrastructure.utils.cache import get_async_redis_connection
from infrastructure.utils.dependencies import get_client_ip_dependency

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def _parse_version(raw_version) -> int:
    """Parse a Redis version value into an integer."""
    if isinstance(raw_version, bytes):
        return int(raw_version.decode("utf-8"))
    return int(raw_version)


async def check_user_token_version_async(
    user_id: str, token_version: int, redis_client
) -> bool:
    """Check asynchronously whether the user's token version is still valid."""
    try:
        user_token_version_key = f"user_token_version:{user_id}"
        current_version = await redis_client.get(user_token_version_key)
        if current_version is None:
            return True
        return token_version >= _parse_version(current_version)
    except Exception as e:
        logger.warning(f"Failed to check user token version: {e}")
        return True


def check_user_token_version(user_id: str, token_version: int, redis_client) -> bool:
    """Check synchronously whether the user's token version is still valid."""
    try:
        user_token_version_key = f"user_token_version:{user_id}"
        current_version = redis_client.get(user_token_version_key)
        if current_version is None:
            return True
        return token_version >= _parse_version(current_version)
    except Exception as e:
        logger.warning(f"Failed to check user token version: {e}")
        return True


async def verify_token_async(token: str, redis_client=None):
    """Verify a JWT token asynchronously against signature, blacklist, and token version."""
    try:
        decode_payload = jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )

        if redis_client:
            token_blacklist_key = f"blacklist_token:{token}"
            if await redis_client.exists(token_blacklist_key):
                raise AuthorizationError("Token已被撤销")

            user_id = decode_payload.get("sub")
            token_version = decode_payload.get("token_version", 0)
            if user_id and not await check_user_token_version_async(
                user_id, token_version, redis_client
            ):
                raise AuthorizationError("Token版本已失效")

        return decode_payload
    except jwt.ExpiredSignatureError:
        raise AuthorizationError("Token已过期")
    except jwt.InvalidTokenError:
        raise AuthorizationError("Token不合法")


def verify_token(token: str, redis_client=None):
    """Verify a JWT token synchronously against signature, blacklist, and token version."""
    try:
        decode_payload = jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )

        if redis_client:
            token_blacklist_key = f"blacklist_token:{token}"
            if redis_client.exists(token_blacklist_key):
                raise AuthorizationError("Token已被撤销")

            user_id = decode_payload.get("sub")
            token_version = decode_payload.get("token_version", 0)
            if user_id and not check_user_token_version(user_id, token_version, redis_client):
                raise AuthorizationError("Token版本已失效")

        return decode_payload
    except jwt.ExpiredSignatureError:
        raise AuthorizationError("Token已过期")
    except jwt.InvalidTokenError:
        raise AuthorizationError("Token不合法")


def _redis_endpoint(request: Request) -> str:
    redis_pool = getattr(request.app.state, "redis_db", None)
    connection_kwargs = getattr(redis_pool, "connection_kwargs", {}) or {}
    host = connection_kwargs.get("host", "unknown")
    port = connection_kwargs.get("port", "unknown")
    return f"{host}:{port}"


async def check_token(
    request: Request,
    token: str = Depends(oauth2_scheme),
    client_ip: str = Depends(get_client_ip_dependency),
):
    """Verify token validity asynchronously as a FastAPI dependency."""
    try:
        if getattr(request.state, "is_authenticated", False):
            user_info = getattr(request.state, "user_info", None)
            if user_info:
                return user_info

        if hasattr(request.app.state, "redis_db") and request.app.state.redis_db is not None:
            started_at = time.perf_counter()
            try:
                async with get_async_redis_connection(request.app.state.redis_db) as client:
                    payload = await verify_token_async(token, client)
                elapsed_ms = (time.perf_counter() - started_at) * 1000
                if elapsed_ms > 300:
                    logger.warning(
                        f"{client_ip} - High Redis token check latency: {elapsed_ms:.1f}ms, "
                        f"endpoint={_redis_endpoint(request)}"
                    )
                return payload
            except (RedisError, OSError, TimeoutError) as redis_err:
                elapsed_ms = (time.perf_counter() - started_at) * 1000
                logger.warning(
                    f"{client_ip} - Redis unavailable, degrading to stateless JWT check: "
                    f"{type(redis_err).__name__}: {redis_err}, "
                    f"elapsed={elapsed_ms:.1f}ms, endpoint={_redis_endpoint(request)}"
                )

        return verify_token(token)
    except AuthorizationError:
        logger.info(f"{client_ip} - Token validation failed")
        raise


async def revoke_token_async(token: str, redis_client, expire_time: int | None = None) -> bool:
    """Revoke a token asynchronously by adding it to the Redis blacklist."""
    try:
        decode_payload = jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )
        token_blacklist_key = f"blacklist_token:{token}"

        if expire_time is None:
            current_time = int(time.time())
            token_exp = decode_payload.get("exp", current_time)
            expire_time = max(int(token_exp) - current_time, 1)

        started_at = time.perf_counter()
        await redis_client.set(token_blacklist_key, "revoked", ex=expire_time)
        elapsed_ms = (time.perf_counter() - started_at) * 1000
        if elapsed_ms > 300:
            logger.warning(f"High Redis latency while revoking token: {elapsed_ms:.1f}ms")
        logger.debug(f"Token blacklisted: {token[:20]}...")
        return True
    except jwt.InvalidTokenError:
        logger.warning("Attempted to revoke an invalid token")
        return False
    except Exception as e:
        logger.error(f"Failed to revoke token: {e}")
        return False


def revoke_token(token: str, redis_client, expire_time: int | None = None) -> bool:
    """Revoke a token synchronously by adding it to the Redis blacklist."""
    try:
        decode_payload = jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )
        token_blacklist_key = f"blacklist_token:{token}"

        if expire_time is None:
            current_time = int(time.time())
            token_exp = decode_payload.get("exp", current_time)
            expire_time = max(int(token_exp) - current_time, 1)

        redis_client.set(token_blacklist_key, "revoked", ex=expire_time)
        return True
    except jwt.InvalidTokenError:
        logger.warning("Attempted to revoke an invalid token")
        return False
    except Exception as e:
        logger.error(f"Failed to revoke token: {e}")
        return False


async def revoke_user_tokens_async(user_id: str, redis_client) -> None:
    """Revoke all tokens for a user asynchronously by incrementing their token version."""
    try:
        user_token_version_key = f"user_token_version:{user_id}"
        await redis_client.incr(user_token_version_key)
        await redis_client.expire(user_token_version_key, app_settings.jwt.refresh_expire_time * 2)
        logger.info(f"Revoked all tokens for user {user_id}")
    except Exception as e:
        logger.warning(f"Failed to revoke user tokens: {e}")


def revoke_user_tokens(user_id: str, redis_client) -> None:
    """Revoke all tokens for a user synchronously by incrementing their token version."""
    try:
        user_token_version_key = f"user_token_version:{user_id}"
        redis_client.incr(user_token_version_key)
        redis_client.expire(user_token_version_key, app_settings.jwt.refresh_expire_time * 2)
        logger.info(f"Revoked all tokens for user {user_id}")
    except Exception as e:
        logger.warning(f"Failed to revoke user tokens: {e}")
