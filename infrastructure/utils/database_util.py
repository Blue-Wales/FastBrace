#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : database_util.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Dialect-aware database URL builder for Alembic and maintenance scripts
"""

from infrastructure.core.settings import app_settings


def get_database_url(escape_percent: bool = False) -> str:
    """Build a synchronous database URL from application settings."""
    db_config = app_settings.db

    if db_config.drivername.startswith("sqlite"):
        database_url = f"sqlite:///{db_config.database}"
    else:
        driver = db_config.drivername
        if driver == "mysql+asyncmy":
            driver = "mysql+pymysql"
        elif driver == "postgresql+asyncpg":
            driver = "postgresql"
        username = db_config.username.replace("@", "%40")
        password = db_config.password.replace("@", "%40")
        database_url = (
            f"{driver}://{username}:{password}@{db_config.host}:{db_config.port}/{db_config.database}"
        )
        if "mysql" in driver:
            database_url += "?charset=utf8mb4"

    if escape_percent:
        database_url = database_url.replace("%", "%%")
    return database_url
