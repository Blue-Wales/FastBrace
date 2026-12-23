#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Base async application service class and common response builders
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, Protocol

import redis.asyncio as aioredis
from loguru import logger
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto.common import (
    BaseResponseModel,
    PagedDataModel,
    PaginationResponseModel,
    ResponseListModel,
    ResponseModel,
)
from infrastructure.utils import cache as cache_module


class IBaseApplicationService(Protocol):
    """Base application service protocol."""

    db: AsyncSession
    redis_client: aioredis.Redis | None

    async def transaction(self, session: AsyncSession) -> AsyncGenerator[AsyncSession, None]:
        """Nested transaction savepoint support."""
        ...

    @staticmethod
    async def generate_page_response(
        page: int, page_size: int, total: int, items: list, item_class: type[BaseModel]
    ) -> PaginationResponseModel:
        """Build a paginated response."""
        ...

    @staticmethod
    async def generate_response(data: Any, data_class=BaseResponseModel) -> ResponseModel:
        """Build a standard response."""
        ...

    @staticmethod
    async def generate_list_response(
        items: list, item_class: type[BaseModel]
    ) -> ResponseListModel:
        """Build a list response."""
        ...


class BaseApplicationService:
    """Base DDD async application service."""

    def __init__(self, db: AsyncSession, redis_client: aioredis.Redis | None = None):
        self.db = db
        self.redis_client = redis_client
        if self.redis_client is None and cache_module.redis_db is not None:
            if isinstance(cache_module.redis_db, cache_module.InMemoryAsyncRedis):
                self.redis_client = cache_module.redis_db
            else:
                self.redis_client = aioredis.Redis(connection_pool=cache_module.redis_db)

    @asynccontextmanager
    async def transaction(self, session: AsyncSession):
        """Nested transaction savepoint support."""
        try:
            async with session.begin_nested():
                yield session
        except Exception as e:
            logger.error(f"Transaction failed: {e}")
            raise

    @staticmethod
    async def generate_page_response(page, page_size, total, items, item_class):
        """Build a paginated response."""
        page_data = PagedDataModel(
            total=total,
            page=page or 1,
            page_size=page_size or 10,
            items=[item_class(**item.model_dump()) for item in items],
        )
        return PaginationResponseModel(data=page_data)

    @staticmethod
    async def generate_response(data, data_class=BaseResponseModel):
        """Build a standard response."""
        if data_class is BaseResponseModel:
            return ResponseModel(data=data_class(result=data).model_dump())
        return ResponseModel(data=data_class(**data.model_dump()).model_dump())

    @staticmethod
    async def generate_list_response(items, item_class):
        """Build a list response."""
        data_list = [item_class(**item.model_dump()) for item in items]
        return ResponseListModel(data=data_list)
