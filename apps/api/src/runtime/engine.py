"""Runtime Engine — orchestrates mission lifecycle."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import AsyncSessionLocal
from src.core.events import event_bus
from src.models.mission import Mission, MissionStatus

logger = structlog.get_logger(__name__)


class RuntimeEngine:
    """
    Core runtime that manages mission execution.

    The engine intentionally sits in front of LangGraph so the orchestration
    backend can be swapped without touching API, models, or schemas.
    """

    def __init__(self) -> None:
        self._running: dict[str, asyncio.Task[Any]] = {}

    async def submit_mission(self, mission_id: str) -> None:
        """
        Submit a mission for async execution.
        Called as a FastAPI BackgroundTask.
        """
        if mission_id in self._running:
            logger.warning("Mission already running", mission_id=mission_id)
            return

        task = asyncio.create_task(
            self._execute_mission(mission_id),
            name=f"mission-{mission_id}",
        )
        self._running[mission_id] = task
        task.add_done_callback(lambda _: self._running.pop(mission_id, None))

    async def cancel_mission(self, mission_id: str) -> None:
        """Cancel an in-flight mission."""
        task = self._running.get(mission_id)
        if task and not task.done():
            task.cancel()
            logger.info("Mission cancellation requested", mission_id=mission_id)

    async def _execute_mission(self, mission_id: str) -> None:
        """Full mission lifecycle: plan → schedule → supervise → complete."""
        async with AsyncSessionLocal() as db:
            mission = await db.get(Mission, uuid.UUID(mission_id))
            if not mission:
                logger.error("Mission not found", mission_id=mission_id)
                return

            try:
                await self._transition(db, mission, MissionStatus.PLANNING)

                # Import agents lazily to avoid circular imports
                from src.agents.planner import PlannerAgent
                from src.agents.supervisor import SupervisorAgent

                planner = PlannerAgent()
                tasks = await planner.plan(mission, db)

                await self._transition(db, mission, MissionStatus.RUNNING)

                supervisor = SupervisorAgent()
                mission.result = {
                    "task_outputs": await supervisor.execute(mission, tasks, db),
                }

                mission.completed_at = datetime.now(UTC)
                mission.status = MissionStatus.COMPLETED
                await db.commit()

                await event_bus.publish(
                    "mission.completed",
                    {"mission_id": mission_id, "title": mission.title},
                )
                logger.info("Mission completed", mission_id=mission_id)

            except asyncio.CancelledError:
                mission.status = MissionStatus.CANCELLED
                await db.commit()
                logger.info("Mission cancelled", mission_id=mission_id)

            except Exception as exc:
                mission.status = MissionStatus.FAILED
                mission.error = str(exc)
                await db.commit()
                logger.error("Mission failed", mission_id=mission_id, error=str(exc), exc_info=True)
                await event_bus.publish(
                    "mission.failed",
                    {"mission_id": mission_id, "error": str(exc)},
                )

    async def _transition(
        self, db: AsyncSession, mission: Mission, new_status: MissionStatus
    ) -> None:
        """Persist a status change and publish an event."""
        old_status = mission.status
        mission.status = new_status
        if new_status == MissionStatus.RUNNING:
            mission.started_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(mission)

        await event_bus.publish(
            "mission.status_changed",
            {
                "mission_id": str(mission.id),
                "from": old_status,
                "to": new_status,
            },
        )
        logger.info("Mission status changed", mission_id=str(mission.id), status=new_status)


# ─── FastAPI Dependency ─────────────────────────────────────────────────────

_engine = RuntimeEngine()


def get_engine() -> RuntimeEngine:
    return _engine
