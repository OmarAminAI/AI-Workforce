"""Durable Taskiq Redis Streams delivery and stranded-mission reconciliation."""

from __future__ import annotations

import asyncio
import socket
from contextlib import suppress
from datetime import UTC, datetime, timedelta

import structlog
from redis.exceptions import RedisError
from sqlalchemy import or_, select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from taskiq import SmartRetryMiddleware, TaskiqEvents, TaskiqState
from taskiq_redis import RedisStreamBroker

from src.core.config import settings
from src.core.database import AsyncSessionLocal
from src.core.redis import get_redis
from src.models.mission import Mission, MissionStatus
from src.runtime.engine import get_engine

logger = structlog.get_logger(__name__)
WORKER_HEARTBEAT_PREFIX = "workforce:worker:heartbeat:"
WORKER_HEARTBEAT_KEY = f"{WORKER_HEARTBEAT_PREFIX}{socket.gethostname()}"

broker = RedisStreamBroker(
    settings.redis_url,
    idle_timeout=5_000,
).with_middlewares(
    SmartRetryMiddleware(
        default_retry_count=5,
        default_delay=1,
        use_jitter=True,
        use_delay_exponent=True,
        max_delay_exponent=30,
        types_of_exceptions=(OperationalError, RedisError),
    )
)

_heartbeat_task: asyncio.Task[None] | None = None


async def _heartbeat_loop() -> None:
    while True:
        redis = await get_redis()
        await redis.set(
            WORKER_HEARTBEAT_KEY,
            datetime.now(UTC).isoformat(),
            ex=settings.worker_heartbeat_ttl,
        )
        await asyncio.sleep(max(1, settings.worker_heartbeat_ttl / 3))


@broker.task
async def wake_recovery_scan() -> None:
    """Wake Redis Stream consumption so the broker auto-claims stale deliveries."""


@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def start_worker_heartbeat(state: TaskiqState) -> None:
    """Publish an expiring proof that a worker process is accepting jobs."""
    del state
    global _heartbeat_task
    _heartbeat_task = asyncio.create_task(_heartbeat_loop())
    await wake_recovery_scan.kiq()


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def stop_worker_heartbeat(state: TaskiqState) -> None:
    """Stop and remove the worker heartbeat during graceful shutdown."""
    del state
    global _heartbeat_task
    if _heartbeat_task is not None:
        _heartbeat_task.cancel()
        with suppress(asyncio.CancelledError):
            await _heartbeat_task
        _heartbeat_task = None
    redis = await get_redis()
    await redis.delete(WORKER_HEARTBEAT_KEY)


@broker.task(retry_on_error=True, max_retries=5)
async def execute_mission_job(mission_id: str) -> None:
    """Execute one idempotent mission delivery in the dedicated worker."""
    await get_engine().execute_mission(mission_id)


async def enqueue_mission(mission_id: str) -> bool:
    """Submit a durable delivery, returning false when Redis is unavailable."""
    try:
        await execute_mission_job.kiq(mission_id)
    except Exception as exc:
        logger.warning("Unable to enqueue mission", mission_id=mission_id, error=str(exc))
        return False
    return True


async def reconcile_missions(
    session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
) -> int:
    """Re-enqueue pending and stale queued intent; duplicate delivery is harmless."""
    cutoff = datetime.now(UTC) - timedelta(seconds=settings.queue_stale_after)
    async with session_factory() as db:
        result = await db.execute(
            select(Mission.id).where(
                or_(
                    Mission.status == MissionStatus.PENDING,
                    ((Mission.status == MissionStatus.QUEUED) & (Mission.updated_at < cutoff)),
                )
            )
        )
        mission_ids = list(result.scalars().all())

    queued = 0
    for mission_id in mission_ids:
        if not await enqueue_mission(str(mission_id)):
            continue
        async with session_factory() as db:
            await db.execute(
                update(Mission)
                .where(
                    Mission.id == mission_id,
                    Mission.status.in_([MissionStatus.PENDING, MissionStatus.QUEUED]),
                )
                .values(status=MissionStatus.QUEUED)
            )
            await db.commit()
        queued += 1
    return queued
