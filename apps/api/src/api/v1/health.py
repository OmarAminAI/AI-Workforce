"""Health check endpoints."""

import time
from typing import Any

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.database import get_db
from src.core.redis import get_redis
from src.runtime.queue import WORKER_HEARTBEAT_PREFIX

logger = structlog.get_logger(__name__)
router = APIRouter()

_start_time = time.time()


@router.get("/health")
async def health_check(
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Full health check including DB and Redis connectivity."""
    checks: dict[str, str] = {}

    # Database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc}"

    # Redis
    try:
        redis = await get_redis()
        await redis.ping()
        checks["redis"] = "ok"
        worker_keys = [key async for key in redis.scan_iter(match=f"{WORKER_HEARTBEAT_PREFIX}*")]
        checks["worker"] = "ok" if worker_keys else "stale"
    except Exception as exc:
        checks["redis"] = f"error: {exc}"
        checks["worker"] = "unavailable"

    overall = "ok" if all(v == "ok" for v in checks.values()) else "degraded"

    return {
        "status": overall,
        "version": settings.app_version,
        "env": settings.app_env,
        "uptime_seconds": round(time.time() - _start_time, 1),
        "checks": checks,
    }


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    """Kubernetes liveness probe — just confirms the process is alive."""
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Kubernetes readiness probe — confirms DB is reachable."""
    await db.execute(text("SELECT 1"))
    return {"status": "ok"}
