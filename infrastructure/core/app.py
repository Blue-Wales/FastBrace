#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : app.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : FastAPI application factory
"""

import importlib
import pkgutil
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from loguru import logger

from infrastructure.core.error_handler import init_error_handler
from infrastructure.core.log import ModulesForLogger, init_logger
from infrastructure.core.middlewares import init_middlewares
from infrastructure.core.routers import init_router
from infrastructure.core.settings import AppSettings
from infrastructure.utils.cache import init_cache
from infrastructure.utils.context import load_current_user_context
from infrastructure.utils.database import init_database
from infrastructure.utils.openapi_examples import install_openapi_examples


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager that disposes async database and Redis pools on shutdown."""
    yield

    await app.state.engine.dispose()

    await app.state.redis_db.disconnect()


def create_app(app_settings: AppSettings) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    init_logger(ModulesForLogger.API)

    # Preload modules to register beans and event handlers
    auto_load_modules(
        base_packages=[
            "application.file_app",
            "application.permission_app",
            "application.role_app",
            "application.user_app",
            "domain.events.user_events",
            "domain.repo.file_repo",
            "domain.repo.permission_resource_repo",
            "domain.repo.role_repo",
            "domain.repo.user_repo",
            "domain.service.email_service",
            "domain.service.permission_service",
            "domain.service.role_service",
            "domain.service.user_service",
            "infrastructure.models.file",
            "infrastructure.models.permission_resources",
            "infrastructure.models.role",
            "infrastructure.models.user",
            "infrastructure.events",
            "event_handlers.email_send_handler",
        ]
    )
    # Initialize database engine and Redis pool
    db_engine = init_database(app_settings.db)
    redis_db = init_cache(app_settings.redis_db)
    # Create FastAPI instance
    app = FastAPI(
        title=app_settings.service_name,
        version=app_settings.service_version,
        docs_url="/docs" if app_settings.env != "prod" else None,
        redoc_url="/redoc" if app_settings.env != "prod" else None,
        openapi_url="/openapi.json" if app_settings.env != "prod" else None,
        lifespan=lifespan,
        dependencies=[Depends(load_current_user_context)],
        swagger_ui_init_oauth={
            "clientId": "admin",
            "appName": "FastBrace",
        },
        swagger_ui_parameters={
            "defaultModelsExpandDepth": -1,
            "defaultModelExpandDepth": -1,
            "docExpansion": "none",
            "syntaxHighlight": False,
        },
    )

    app.state.engine = db_engine
    app.state.redis_db = redis_db

    init_error_handler(app)
    init_middlewares(app)
    init_router(app, app_settings=app_settings)
    install_openapi_examples(app)

    if app_settings.object_storage.provider == "local":
        local_upload_dir = Path(app_settings.object_storage.local_dir).resolve()
        local_upload_dir.mkdir(parents=True, exist_ok=True)
        app.mount("/uploads", StaticFiles(directory=str(local_upload_dir)), name="uploads")

    return app


def auto_load_modules(base_packages: list[str]):
    """Auto-discover and import modules under the given base packages."""
    for base_pkg in base_packages:
        try:
            pkg = importlib.import_module(base_pkg)
            pkg_path = getattr(pkg, "__path__", None)
            if not pkg_path:
                continue
            prefix = pkg.__name__ + "."
            for _, module_name, _ in pkgutil.walk_packages(pkg_path, prefix):
                short_name = module_name.split(".")[-1]
                if short_name != "base":
                    importlib.import_module(module_name)
                    logger.debug(f"Module loaded: {module_name}")
        except ImportError as e:
            logger.warning(f"Failed to load base package: {base_pkg} - {e!s}")
