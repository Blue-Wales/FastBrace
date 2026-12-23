#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : cache.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async and sync Redis connection pool helpers with in-memory fallback for quickstart and tests
"""

import functools
import os
import time
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager

import redis
import redis.asyncio as aioredis
from loguru import logger

from infrastructure.core.settings import RedisDB, app_settings


class InMemoryAsyncRedis:
    """Lightweight async Redis-compatible in-memory store for zero-config quickstart and tests."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[bytes, float | None]] = {}

    def _purge_if_expired(self, key: str) -> None:
        item = self._store.get(key)
        if item is not None:
            _, expires_at = item
            if expires_at is not None and time.monotonic() >= expires_at:
                self._store.pop(key, None)

    async def ping(self) -> bool:
        """Respond to health check pings."""
        return True

    async def get(self, key: str) -> bytes | None:
        """Retrieve a value by key."""
        self._purge_if_expired(key)
        item = self._store.get(key)
        return item[0] if item is not None else None

    async def mget(self, *keys: str) -> list[bytes | None]:
        """Retrieve multiple values by keys."""
        return [await self.get(k) for k in keys]

    async def set(self, key: str, value: str | bytes | int, ex: int | None = None) -> bool:
        """Set a key with optional TTL in seconds."""
        raw = value if isinstance(value, bytes) else str(value).encode("utf-8")
        expires_at = time.monotonic() + ex if ex is not None else None
        self._store[key] = (raw, expires_at)
        return True

    async def exists(self, key: str) -> int:
        """Return 1 if key exists and is not expired, else 0."""
        self._purge_if_expired(key)
        return 1 if key in self._store else 0

    async def incr(self, key: str) -> int:
        """Increment an integer key and return the new value."""
        self._purge_if_expired(key)
        current = await self.get(key)
        new_val = (int(current.decode("utf-8")) if current is not None else 0) + 1
        expires_at = self._store[key][1] if key in self._store else None
        self._store[key] = (str(new_val).encode("utf-8"), expires_at)
        return new_val

    async def expire(self, key: str, seconds: int) -> bool:
        """Update TTL for an existing key."""
        self._purge_if_expired(key)
        item = self._store.get(key)
        if item is None:
            return False
        self._store[key] = (item[0], time.monotonic() + seconds)
        return True

    async def delete(self, *keys: str) -> int:
        """Delete one or more keys and return count deleted."""
        removed = 0
        for key in keys:
            if self._store.pop(key, None) is not None:
                removed += 1
        return removed

    async def aclose(self) -> None:
        """No-op close hook matching redis.asyncio.Redis."""
        return

    async def disconnect(self) -> None:
        """Clear in-memory store on shutdown."""
        self._store.clear()


redis_db: aioredis.ConnectionPool | InMemoryAsyncRedis | None = None
sync_redis_db: redis.ConnectionPool | None = None

# Redis connection timeout configuration (seconds)
_SOCKET_CONNECT_TIMEOUT = float(os.getenv("REDIS_SOCKET_CONNECT_TIMEOUT", "1"))
_SOCKET_TIMEOUT = float(os.getenv("REDIS_SOCKET_TIMEOUT", "2"))
_MAX_CONNECTIONS = int(os.getenv("REDIS_MAX_CONNECTIONS", "50"))


def init_cache(redis_config: RedisDB) -> aioredis.ConnectionPool | InMemoryAsyncRedis:
    """Initialize async and sync Redis pools, or an in-memory fallback when backend='memory'."""
    global redis_db, sync_redis_db
    if getattr(redis_config, "backend", "redis") == "memory":
        redis_db = InMemoryAsyncRedis()
        sync_redis_db = None
        logger.debug("Initialized in-memory async cache backend (no external Redis required)")
        return redis_db

    redis_db = aioredis.ConnectionPool(
        host=redis_config.host,
        password=redis_config.password or None,
        port=redis_config.port,
        socket_connect_timeout=_SOCKET_CONNECT_TIMEOUT,
        socket_timeout=_SOCKET_TIMEOUT,
        max_connections=_MAX_CONNECTIONS,
        health_check_interval=30,
    )
    sync_redis_db = redis.ConnectionPool(
        host=redis_config.host,
        password=redis_config.password or None,
        port=redis_config.port,
        socket_connect_timeout=_SOCKET_CONNECT_TIMEOUT,
        socket_timeout=_SOCKET_TIMEOUT,
        max_connections=_MAX_CONNECTIONS,
        health_check_interval=30,
    )
    logger.info(
        f"Redis pool initialized: {redis_config.host}:{redis_config.port}, "
        f"connect_timeout={_SOCKET_CONNECT_TIMEOUT}s, socket_timeout={_SOCKET_TIMEOUT}s, "
        f"max_connections={_MAX_CONNECTIONS}, "
        f"password={'configured' if redis_config.password else 'none'}"
    )
    return redis_db


@asynccontextmanager
async def get_async_redis_connection(
    db_pool: aioredis.ConnectionPool | InMemoryAsyncRedis | None = None,
) -> AsyncGenerator[aioredis.Redis | InMemoryAsyncRedis, None]:
    """Yield an async Redis client (or in-memory fallback client)."""
    pool = db_pool or redis_db
    if pool is None:
        raise RuntimeError("Redis pool not initialized. Call init_cache() first.")
    if isinstance(pool, InMemoryAsyncRedis):
        yield pool
        return
    client = aioredis.Redis(connection_pool=pool)
    try:
        yield client
    finally:
        await client.aclose()


@contextmanager
def get_redis_connection(
    db_pool: redis.ConnectionPool | None = None,
) -> Generator[redis.Redis, None, None]:
    """Yield a synchronous Redis client for Celery workers or legacy sync helpers."""
    pool = db_pool or sync_redis_db
    if pool is None:
        raise RuntimeError("Sync Redis pool not initialized. Call init_cache() first.")
    client = redis.Redis(connection_pool=pool)
    try:
        yield client
    finally:
        client.close()


def access_token_cache(func):
    """Cache sync access-token responses in Redis."""

    @functools.wraps(func)
    def wrapper(corp_id, corp_secret):
        with get_redis_connection(sync_redis_db) as r:
            result = r.get(f"{corp_id}-{corp_secret}")
            if not result:
                result = func(corp_id, corp_secret)
                r.set(f"{corp_id}-{corp_secret}", result, ex=6000)
            return result

    return wrapper


def easy_sign_cache(func):
    """Cache async signing key pairs in Redis or in-memory fallback."""

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        pool = redis_db or init_cache(app_settings.redis_db)
        async with get_async_redis_connection(pool) as r:
            pub_key, pri_key = await r.mget("easy_pub_key", "easy_pri_key")
            if not pub_key or not pri_key:
                pub_key, pri_key = await func(*args, **kwargs)
                await r.set("easy_pub_key", pub_key, ex=60 * 60 * 24)
                await r.set("easy_pri_key", pri_key, ex=60 * 60 * 24)
            return pub_key, pri_key

    return wrapper
