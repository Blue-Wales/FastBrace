#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : database.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import traceback
from contextlib import contextmanager

from loguru import logger
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, scoped_session, sessionmaker

from infrastructure.core.error_handler import DuplicateEntryError

session_maker_local: scoped_session[Session] | None = None

Base = declarative_base()


def init_database(db: BaseModel):
    """Initialize the database connection pool and create the session factory.

    :param db: Database configuration model containing drivername, username,
        password, host, port, and database.
    :return: SQLAlchemy Engine instance
    """
    global session_maker_local
    db_url = URL.create(
        drivername=db.drivername,
        username=db.username,
        password=db.password,
        host=db.host,
        port=db.port,
        database=db.database,
    )

    # Create database engine and configure connection pool parameters
    engine = create_engine(
        db_url,
        pool_size=15,  # Base connection pool size
        max_overflow=5,  # Max connections allowed beyond pool_size
        pool_recycle=3600,  # Connection recycle interval (seconds)
        pool_pre_ping=True,  # Verify connection liveness before checkout
    )

    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    # Create scoped session factory bound to the engine
    session_maker_local = scoped_session(session_factory)

    return engine


async def get_db():
    """Yield a database session."""
    if session_maker_local is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    db = session_maker_local()
    try:
        yield db
        db.commit()
    except IntegrityError as e:
        db.rollback()
        if "Duplicate entry" in str(e):
            logger.debug(f"重复信息插入: {e}，traceback: {traceback.format_exc()}")
            raise DuplicateEntryError("重复信息插入")
        else:
            logger.error(f"数据库插入错误: {e}，traceback: {traceback.format_exc()}")
            raise e
    except Exception as e:
        logger.error(f"异常信息: {e}，traceback: {traceback.format_exc()}")
        db.rollback()
        raise
    finally:
        session_maker_local.remove()


@contextmanager
def celery_db():
    """Yield a database session."""
    if session_maker_local is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    db = session_maker_local()
    try:
        yield db
        db.commit()
    except Exception as e:
        logger.error(f"{e}")
        db.rollback()
        raise
    finally:
        session_maker_local.remove()
