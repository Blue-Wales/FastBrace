#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : jwt_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from loguru import logger

from infrastructure.core.error_handler import AuthorizationError
from infrastructure.core.settings import app_settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def _create_token(data: dict, expire_time: int, redis_client=None):
    """Create a JWT token.

    :param data: Token payload data
    :param expire_time: Expiration time in seconds
    :param redis_client: Redis client used to fetch the user's token version
    :return: Encoded JWT token
    """
    if not redis_client:
        logger.warning("Redis客户端未初始化，JWT token部分功能无法使用")

    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(seconds=expire_time)
    to_encode.update({"exp": expire})

    # Add token version (used for batch revocation of user tokens).
    # If Redis is unavailable, fall back to token_version=0 so login still succeeds.
    if redis_client and "sub" in data:
        user_id = data["sub"]
        user_token_version_key = f"user_token_version:{user_id}"
        try:
            token_version = redis_client.get(user_token_version_key)
            if token_version:
                to_encode["token_version"] = int(token_version.decode("utf-8"))
            else:
                to_encode["token_version"] = 0
        except Exception as err:
            logger.warning(f"Redis 获取用户token版本号失败，降级处理（token_version=0）: {err}")
            to_encode["token_version"] = 0

    return jwt.encode(to_encode, app_settings.jwt.secret_key, algorithm=app_settings.jwt.algorithm)


def create_access_token(data: dict, redis_client=None):
    """Create an access token.

    :param data: Token payload data
    :param redis_client: Redis client
    :return: Encoded JWT token
    """
    return _create_token(data, app_settings.jwt.expire_time, redis_client)


def create_refresh_token(data: dict, redis_client=None):
    """Create a refresh token.

    :param data: Token payload data
    :param redis_client: Redis client
    :return: Encoded JWT token
    """
    return _create_token(data, app_settings.jwt.refresh_expire_time, redis_client)


async def check_token(token: str = Depends(oauth2_scheme)):
    """Validate a JWT token and return its decoded payload.

    :param token: Bearer JWT token
    :return: Decoded token payload
    """
    try:
        return jwt.decode(
            token, app_settings.jwt.secret_key, algorithms=[app_settings.jwt.algorithm]
        )
    except jwt.ExpiredSignatureError:
        raise AuthorizationError("Token expired")
    except jwt.InvalidTokenError:
        raise AuthorizationError("Invalid token")
