#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : database.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async SQLAlchemy 2.0 database engine/session management with sync Celery support
"""

import traceback
from collections.abc import AsyncGenerator, Generator
from contextlib import contextmanager

from loguru import logger
from pydantic import BaseModel
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from infrastructure.core.error_handler import DuplicateEntryError

async_engine: AsyncEngine | None = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None

sync_engine: Engine | None = None
sync_session_factory: sessionmaker[Session] | None = None

Base = declarative_base()

_ASYNC_DRIVER_MAP: dict[str, str] = {
    "mysql": "mysql+asyncmy",
    "mysql+pymysql": "mysql+asyncmy",
    "mysql+mysqldb": "mysql+asyncmy",
    "mysql+asyncmy": "mysql+asyncmy",
    "sqlite": "sqlite+aiosqlite",
    "sqlite+pysqlite": "sqlite+aiosqlite",
    "sqlite+aiosqlite": "sqlite+aiosqlite",
    "postgresql": "postgresql+asyncpg",
    "postgresql+psycopg2": "postgresql+asyncpg",
    "postgresql+psycopg": "postgresql+asyncpg",
    "postgresql+asyncpg": "postgresql+asyncpg",
}

_SYNC_DRIVER_MAP: dict[str, str] = {
    "mysql": "mysql+pymysql",
    "mysql+asyncmy": "mysql+pymysql",
    "mysql+pymysql": "mysql+pymysql",
    "sqlite": "sqlite",
    "sqlite+aiosqlite": "sqlite",
    "sqlite+pysqlite": "sqlite",
    "postgresql": "postgresql",
    "postgresql+asyncpg": "postgresql",
    "postgresql+psycopg2": "postgresql+psycopg2",
}


def build_async_url(db: BaseModel) -> URL:
    """Build an async SQLAlchemy URL from database settings."""
    drivername = _ASYNC_DRIVER_MAP.get(db.drivername, db.drivername)
    if drivername.startswith("sqlite"):
        return URL.create(drivername=drivername, database=db.database)
    return URL.create(
        drivername=drivername,
        username=db.username,
        password=db.password,
        host=db.host,
        port=db.port,
        database=db.database,
    )


def build_sync_url(db: BaseModel) -> URL:
    """Build a synchronous SQLAlchemy URL for Celery workers and migration scripts."""
    drivername = _SYNC_DRIVER_MAP.get(db.drivername, db.drivername)
    if drivername.startswith("sqlite"):
        return URL.create(drivername=drivername, database=db.database)
    return URL.create(
        drivername=drivername,
        username=db.username,
        password=db.password,
        host=db.host,
        port=db.port,
        database=db.database,
    )


def init_sync_database(db: BaseModel) -> Engine:
    """Initialize the synchronous SQLAlchemy engine and session factory for Celery/CLI."""
    global sync_engine, sync_session_factory
    db_url = build_sync_url(db)
    is_sqlite = db_url.drivername.startswith("sqlite")
    engine_kwargs = (
        {"connect_args": {"check_same_thread": False}}
        if is_sqlite
        else {
            "pool_size": 10,
            "max_overflow": 5,
            "pool_recycle": 3600,
            "pool_pre_ping": True,
        }
    )
    sync_engine = create_engine(db_url, **engine_kwargs)
    sync_session_factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        bind=sync_engine,
    )
    return sync_engine


def init_database(db: BaseModel) -> AsyncEngine:
    """Initialize the async SQLAlchemy 2.0 engine and session factory.

    Also initializes the synchronous session factory so Celery workers and CLI
    helpers continue to work seamlessly.
    """
    global async_engine, async_session_factory
    db_url = build_async_url(db)
    is_sqlite = db_url.drivername.startswith("sqlite")
    engine_kwargs = (
        {}
        if is_sqlite
        else {
            "pool_size": 15,
            "max_overflow": 5,
            "pool_recycle": 3600,
            "pool_pre_ping": True,
        }
    )
    async_engine = create_async_engine(db_url, **engine_kwargs)
    async_session_factory = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    init_sync_database(db)
    return async_engine


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session for FastAPI request handlers."""
    if async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    async with async_session_factory() as db:
        try:
            yield db
            await db.commit()
        except IntegrityError as e:
            await db.rollback()
            err_msg = str(e)
            if "Duplicate entry" in err_msg or "UNIQUE constraint failed" in err_msg:
                logger.debug(f"Duplicate entry error: {e}, traceback: {traceback.format_exc()}")
                raise DuplicateEntryError("重复信息插入")
            logger.error(f"Database integrity error: {e}, traceback: {traceback.format_exc()}")
            raise e
        except Exception as e:
            logger.error(f"Database session error: {e}, traceback: {traceback.format_exc()}")
            await db.rollback()
            raise


@contextmanager
def celery_db() -> Generator[Session, None, None]:
    """Yield a synchronous database session for Celery workers and scripts."""
    if sync_session_factory is None:
        raise RuntimeError("Sync database not initialized. Call init_sync_database() first.")
    with sync_session_factory() as db:
        try:
            yield db
            db.commit()
        except Exception as e:
            logger.error(f"{e}")
            db.rollback()
            raise
