"""Runtime engine — idempotent mission orchestration and recovery."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from sqlalchemy import select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.agents.base import ClockCallable, utc_now
from src.core.database import AsyncSessionLocal
from src.core.events import EventBus, event_bus
from src.models.mission import Mission, MissionStatus
from src.models.task import Task, TaskStatus

logger = structlog.get_logger(__name__)

ACTIVE_MISSION_STATUSES = {
    MissionStatus.PENDING,
    MissionStatus.QUEUED,
    MissionStatus.PLANNING,
    MissionStatus.RUNNING,
}
TERMINAL_MISSION_STATUSES = {
    MissionStatus.COMPLETED,
    MissionStatus.FAILED,
    MissionStatus.CANCELLED,
}
MISSION_TRANSITIONS: dict[MissionStatus, set[MissionStatus]] = {
    MissionStatus.PENDING: {MissionStatus.QUEUED, MissionStatus.CANCELLED},
    MissionStatus.QUEUED: {MissionStatus.PLANNING, MissionStatus.CANCELLED},
    MissionStatus.PLANNING: {
        MissionStatus.RUNNING,
        MissionStatus.FAILED,
        MissionStatus.CANCELLED,
    },
    MissionStatus.RUNNING: {
        MissionStatus.COMPLETED,
        MissionStatus.FAILED,
        MissionStatus.CANCELLED,
    },
    MissionStatus.COMPLETED: set(),
    MissionStatus.FAILED: set(),
    MissionStatus.CANCELLED: set(),
}

EnqueueCallable = Callable[[str], Awaitable[bool]]


class RuntimeEngine:
    """Coordinate mission lifecycle with resumable, at-least-once execution."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
        events: EventBus = event_bus,
        sleeper: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: ClockCallable = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._events = events
        self._sleeper = sleeper
        self._clock = clock
        self._enqueue: EnqueueCallable | None = None

    def set_enqueuer(self, enqueue: EnqueueCallable | None) -> None:
        self._enqueue = enqueue

    async def submit_mission(self, mission_id: str) -> bool:
        """Submit through the configured durable broker."""
        if self._enqueue is None:
            logger.warning("Mission broker unavailable", mission_id=mission_id)
            return False
        try:
            return await self._enqueue(mission_id)
        except Exception as exc:
            logger.warning(
                "Mission queue submission failed",
                mission_id=mission_id,
                error=str(exc),
            )
            return False

    async def execute_mission(self, mission_id: str) -> dict[str, Any] | None:
        """Execute or resume a mission. Safe to call for duplicate deliveries."""
        mission_uuid = uuid.UUID(mission_id)
        async with self._mission_lock(mission_uuid) as acquired:
            if not acquired:
                logger.info("Duplicate mission delivery ignored", mission_id=mission_id)
                return None
            return await self._execute_locked(mission_uuid)

    async def cancel_mission(self, mission_id: str) -> None:
        """Cancellation is durable state; queued workers will observe it."""
        mission_uuid = uuid.UUID(mission_id)
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_uuid)
            if mission is None:
                return
            mission.status = MissionStatus.CANCELLED
            mission.completed_at = self._clock()
            await db.commit()
        await self._events.publish("mission.cancelled", {"mission_id": mission_id})

    async def _execute_locked(self, mission_id: uuid.UUID) -> dict[str, Any] | None:
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_id)
            if mission is None:
                logger.error("Mission not found", mission_id=str(mission_id))
                return None
            if mission.status in TERMINAL_MISSION_STATUSES:
                return mission.result
            initial_status = mission.status

        try:
            from src.agents.planner import PlannerAgent
            from src.agents.supervisor import MissionCancelledError, SupervisorAgent

            if initial_status != MissionStatus.RUNNING:
                if initial_status == MissionStatus.PENDING:
                    await self._transition(mission_id, MissionStatus.QUEUED)
                if initial_status in {MissionStatus.PENDING, MissionStatus.QUEUED}:
                    await self._transition(mission_id, MissionStatus.PLANNING)
                async with self._session_factory() as db:
                    mission = await db.get(Mission, mission_id)
                    if mission is None or mission.status == MissionStatus.CANCELLED:
                        return None
                    await PlannerAgent(self._sleeper, self._events, self._clock).plan(mission, db)
                    await db.commit()

            await self._reset_interrupted_tasks(mission_id)
            if initial_status != MissionStatus.RUNNING:
                await self._transition(mission_id, MissionStatus.RUNNING)

            async with self._session_factory() as db:
                tasks_result = await db.execute(
                    select(Task).where(Task.mission_id == mission_id).order_by(Task.order)
                )
                tasks = list(tasks_result.scalars().all())

            summary = await SupervisorAgent(
                self._session_factory,
                self._sleeper,
                self._events,
                self._clock,
            ).execute(mission_id, tasks)
            result: dict[str, Any] = {
                "task_outputs": summary.outputs,
                "completed_task_ids": [str(task_id) for task_id in summary.completed_task_ids],
                "failed_tasks": [
                    {
                        "task_id": str(failure.task_id),
                        "name": failure.name,
                        "error": failure.error,
                    }
                    for failure in summary.failures
                ],
                "skipped_task_ids": [str(task_id) for task_id in summary.skipped_task_ids],
            }
            final_status = MissionStatus.FAILED if summary.failures else MissionStatus.COMPLETED
            error = (
                "; ".join(f"{failure.name}: {failure.error}" for failure in summary.failures)
                if summary.failures
                else None
            )
            await self._finish(mission_id, final_status, result, error)
            return result

        except MissionCancelledError:
            logger.info("Mission cancellation observed", mission_id=str(mission_id))
            return None
        except asyncio.CancelledError:
            if await self._is_user_cancelled(mission_id):
                logger.info("Mission cancelled", mission_id=str(mission_id))
                return None
            logger.info(
                "Mission interrupted; delivery remains resumable",
                mission_id=str(mission_id),
            )
            raise
        except OperationalError:
            logger.warning(
                "Transient database failure; queue delivery may retry",
                mission_id=str(mission_id),
            )
            raise
        except Exception as exc:
            await self._finish(mission_id, MissionStatus.FAILED, None, str(exc))
            logger.error(
                "Mission failed",
                mission_id=str(mission_id),
                error=str(exc),
                exc_info=True,
            )
            await self._events.publish(
                "mission.failed",
                {"mission_id": str(mission_id), "error": str(exc)},
            )
            return None

    async def _transition(self, mission_id: uuid.UUID, new_status: MissionStatus) -> None:
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_id)
            if mission is None or mission.status == MissionStatus.CANCELLED:
                return
            old_status = mission.status
            if new_status not in MISSION_TRANSITIONS[old_status]:
                raise ValueError(f"Invalid mission transition: {old_status} -> {new_status}")
            mission.status = new_status
            if new_status == MissionStatus.RUNNING and mission.started_at is None:
                mission.started_at = self._clock()
            await db.commit()
        await self._events.publish(
            "mission.status_changed",
            {"mission_id": str(mission_id), "from": old_status, "to": new_status},
        )

    async def _finish(
        self,
        mission_id: uuid.UUID,
        status: MissionStatus,
        result: dict[str, Any] | None,
        error: str | None,
    ) -> None:
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_id)
            if mission is None or mission.status == MissionStatus.CANCELLED:
                return
            mission.status = status
            mission.result = result
            mission.error = error
            mission.completed_at = self._clock()
            await db.commit()
            title = mission.title
        await self._events.publish(
            f"mission.{status.value}",
            {"mission_id": str(mission_id), "title": title},
        )

    async def _reset_interrupted_tasks(self, mission_id: uuid.UUID) -> None:
        async with self._session_factory() as db:
            await db.execute(
                update(Task)
                .where(
                    Task.mission_id == mission_id,
                    Task.status.in_([TaskStatus.RUNNING, TaskStatus.RETRYING]),
                )
                .values(status=TaskStatus.PENDING)
            )
            await db.commit()

    async def _is_user_cancelled(self, mission_id: uuid.UUID) -> bool:
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_id)
            return mission is not None and mission.status == MissionStatus.CANCELLED

    def _mission_lock(self, mission_id: uuid.UUID) -> _MissionLock:
        return _MissionLock(self._session_factory, mission_id)


class _MissionLock:
    """PostgreSQL advisory lock with a process-local test fallback."""

    _local_locks: set[uuid.UUID] = set()

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        mission_id: uuid.UUID,
    ) -> None:
        self._session_factory = session_factory
        self._mission_id = mission_id
        self._db: AsyncSession | None = None
        self._postgres = False
        self._acquired = False
        self._lock_key = int.from_bytes(mission_id.bytes[:8], byteorder="big", signed=True)

    async def __aenter__(self) -> bool:
        self._db = self._session_factory()
        bind = self._db.get_bind()
        self._postgres = bind.dialect.name == "postgresql"
        if self._postgres:
            result = await self._db.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": self._lock_key}
            )
            self._acquired = bool(result.scalar_one())
        elif self._mission_id not in self._local_locks:
            self._local_locks.add(self._mission_id)
            self._acquired = True
        return self._acquired

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        if self._db is None:
            return
        if self._acquired and self._postgres:
            await self._db.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": self._lock_key})
        elif self._acquired:
            self._local_locks.discard(self._mission_id)
        await self._db.close()


_engine = RuntimeEngine()


def get_engine() -> RuntimeEngine:
    return _engine
