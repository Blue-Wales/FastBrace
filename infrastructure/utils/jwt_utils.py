#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : jwt_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async and sync JWT token creation utilities
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from loguru import logger

from infrastructure.core.error_handler import AuthorizationError
from infrastructure.core.settings import app_settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def _encode_token_payload(data: dict, expire_time: int, token_version: int | None = None) -> str:
    """Encode a JWT payload with expiration and optional token version."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(seconds=expire_time)
    to_encode.update({"exp": expire})
    if token_version is not None:
        to_encode["token_version"] = token_version
    return jwt.encode(to_encode, app_settings.jwt.secret_key, algorithm=app_settings.jwt.algorithm)


def _parse_token_version(raw_version) -> int:
    """Parse a Redis token version value into an integer."""
    if raw_version is None:
        return 0
    if isinstance(raw_version, bytes):
        return int(raw_version.decode("utf-8"))
    return int(raw_version)


async def _create_token_async(data: dict, expire_time: int, redis_client=None) -> str:
    """Create a JWT token asynchronously using an async Redis client."""
    token_version: int | None = None
    if not redis_client:
        logger.warning("Redis client is not initialized; skipping token_version lookup")
    elif "sub" in data:
        user_id = data["sub"]
        user_token_version_key = f"user_token_version:{user_id}"
        try:
            raw_version = await redis_client.get(user_token_version_key)
            token_version = _parse_token_version(raw_version)
        except Exception as err:
            logger.warning(f"Failed to fetch token_version from Redis; defaulting to 0: {err}")
            token_version = 0
    return _encode_token_payload(data, expire_time, token_version)


async def create_access_token_async(data: dict, redis_client=None) -> str:
    """Create an access token asynchronously."""
    return await _create_token_async(data, app_settings.jwt.expire_time, redis_client)


async def create_refresh_token_async(data: dict, redis_client=None) -> str:
    """Create a refresh token asynchronously."""
    return await _create_token_async(data, app_settings.jwt.refresh_expire_time, redis_client)


def _create_token(data: dict, expire_time: int, redis_client=None) -> str:
    """Create a JWT token synchronously."""
    token_version: int | None = None
    if not redis_client:
        logger.warning("Redis client is not initialized; skipping token_version lookup")
    elif "sub" in data:
        user_id = data["sub"]
        user_token_version_key = f"user_token_version:{user_id}"
        try:
            raw_version = redis_client.get(user_token_version_key)
            token_version = _parse_token_version(raw_version)
        except Exception as err:
            logger.warning(f"Failed to fetch token_version from Redis; defaulting to 0: {err}")
            token_version = 0
    return _encode_token_payload(data, expire_time, token_version)


def create_access_token(data: dict, redis_client=None) -> str:
    """Create an access token synchronously."""
    return _create_token(data, app_settings.jwt.expire_time, redis_client)


def create_refresh_token(data: dict, redis_client=None) -> str:
    """Create a refresh token synchronously."""
    return _create_token(data, app_settings.jwt.refresh_expire_time, redis_client)


async def check_token(token: str = Depends(oauth2_scheme)):
    """Validate a JWT token and return its decoded payload."""
    try:
        return jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )
    except jwt.ExpiredSignatureError:
        raise AuthorizationError("Token expired")
    except jwt.InvalidTokenError:
        raise AuthorizationError("Invalid token")
