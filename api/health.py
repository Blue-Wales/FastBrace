#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : health.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Health & Kubernetes probe endpoints
"""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

from infrastructure.core.settings import app_settings
from infrastructure.utils.cache import get_async_redis_connection

health_router = APIRouter()


class HealthResponse(BaseModel):
    """Overall health check response."""

    status: str
    version: str
    environment: str
    timestamp: str
    components: dict[str, Any]


class ComponentStatus(BaseModel):
    """Individual dependency status."""

    status: str
    message: str = ""


async def check_database(request: Request) -> ComponentStatus:
    """Check async database connectivity."""
    try:
        engine = request.app.state.engine
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return ComponentStatus(status="healthy")
    except Exception as e:
        return ComponentStatus(status="unhealthy", message=str(e))


async def check_redis(request: Request) -> ComponentStatus:
    """Check async Redis connectivity."""
    try:
        async with get_async_redis_connection(request.app.state.redis_db) as redis_client:
            await redis_client.ping()
        return ComponentStatus(status="healthy")
    except Exception as e:
        return ComponentStatus(status="unhealthy", message=str(e))


async def _build_health_response(request: Request) -> HealthResponse:
    """Aggregate dependency statuses into HealthResponse."""
    db_status = await check_database(request)
    redis_status = await check_redis(request)
    components = {
        "database": db_status.model_dump(),
        "redis": redis_status.model_dump(),
    }
    overall_status = (
        "degraded" if any(c["status"] == "unhealthy" for c in components.values()) else "healthy"
    )
    return HealthResponse(
        status=overall_status,
        version=app_settings.service_version,
        environment=app_settings.env,
        timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        components=components,
    )


async def _check_readiness(request: Request) -> dict[str, str]:
    """Verify critical dependencies for readiness probe."""
    try:
        db_status = await check_database(request)
        redis_status = await check_redis(request)
        if db_status.status == "healthy" and redis_status.status == "healthy":
            return {"status": "ready"}
        return {"status": "not_ready", "reason": "依赖组件异常"}
    except Exception as e:
        return {"status": "not_ready", "reason": str(e)}


@health_router.get("/health", response_model=HealthResponse, summary="健康检查")
async def health_check(request: Request) -> HealthResponse:
    """Check application and dependency health."""

    return await _build_health_response(request)


@health_router.get("/health/live", summary="存活探针")
async def liveness_probe():
    """Kubernetes liveness probe."""

    return {"status": "alive"}


@health_router.get("/health/ready", summary="就绪探针")
async def readiness_probe(request: Request):
    """Kubernetes readiness probe."""

    return await _check_readiness(request)
