"""BaseAgent — abstract contract for all AI Workforce agents."""

from __future__ import annotations

import abc
import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.events import EventBus, event_bus
from src.models.task import Task, TaskStatus

logger = structlog.get_logger(__name__)

SleepCallable = Callable[[float], Awaitable[None]]
ClockCallable = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class BaseAgent(abc.ABC):
    """
    Abstract base for all agents.

    Each agent:
      - Has a name and type identifier.
      - Receives a task and execution context.
      - Returns structured output data.
      - Reports status changes via the event bus.
    """

    name: str = "BaseAgent"
    agent_type: str = "base"

    def __init__(
        self,
        sleeper: SleepCallable = asyncio.sleep,
        events: EventBus = event_bus,
        clock: ClockCallable = utc_now,
    ) -> None:
        self._sleep = sleeper
        self._events = events
        self._clock = clock

    @abc.abstractmethod
    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Execute the task and return structured output."""
        ...

    async def execute_task(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        """
        Wrapper around `run()` that handles status transitions,
        retries, logging, and event publishing.
        """
        log = logger.bind(
            agent=self.name,
            task_id=str(task.id),
            mission_id=str(task.mission_id),
        )
        while True:
            log.info("Task starting", attempt=task.retry_count + 1)

            task.status = TaskStatus.RUNNING
            task.started_at = task.started_at or self._clock()
            task.agent_type = self.agent_type
            await db.commit()

            await self._events.publish(
                "task.started",
                {
                    "task_id": str(task.id),
                    "mission_id": str(task.mission_id),
                    "agent": self.name,
                },
            )

            try:
                output = await self.run(task, context, db)

                task.status = TaskStatus.COMPLETED
                task.output_data = output
                task.error = None
                task.completed_at = self._clock()
                task.logs = task.logs + [
                    {
                        "ts": self._clock().isoformat(),
                        "level": "info",
                        "msg": f"Task completed by {self.name}",
                    }
                ]
                await db.commit()

                await self._events.publish(
                    "task.completed",
                    {"task_id": str(task.id), "mission_id": str(task.mission_id)},
                )
                log.info("Task completed")
                return output

            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if task.retry_count < task.max_retries:
                    task.retry_count += 1
                    task.status = TaskStatus.RETRYING
                    task.logs = task.logs + [
                        {
                            "ts": self._clock().isoformat(),
                            "level": "warning",
                            "msg": f"Task retry {task.retry_count}/{task.max_retries}: {exc}",
                        }
                    ]
                    await db.commit()
                    log.warning("Task retrying", retry=task.retry_count, error=str(exc))
                    await self._sleep(2 ** (task.retry_count - 1))
                    continue

                task.status = TaskStatus.FAILED
                task.error = str(exc)
                task.completed_at = self._clock()
                task.logs = task.logs + [
                    {
                        "ts": self._clock().isoformat(),
                        "level": "error",
                        "msg": f"Task failed: {exc}",
                    }
                ]
                await db.commit()
                await self._events.publish(
                    "task.failed",
                    {"task_id": str(task.id), "error": str(exc)},
                )
                log.error("Task failed", error=str(exc))
                raise
