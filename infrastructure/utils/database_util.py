#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : database_util.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Database utility module
"""

from infrastructure.core.settings import app_settings


def get_database_url(escape_percent=False):
    """Build the database URL from YAML configuration settings."""
    # Construct database URL
    db_config = app_settings.db

    db_config.username = db_config.username.replace("@", "%40")

    db_config.password = db_config.password.replace("@", "%40")

    database_url = f"{db_config.drivername}://{db_config.username}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"

    # Append charset parameter for MySQL drivers
    if "mysql" in db_config.drivername:
        database_url += "?charset=utf8mb4"

    if escape_percent:
        database_url = database_url.replace("%", "%%")
    return database_url
