"""BaseAgent — abstract contract for all AI Workforce agents."""

from __future__ import annotations

import abc
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.events import event_bus
from src.models.task import Task, TaskStatus

if TYPE_CHECKING:
    pass

logger = structlog.get_logger(__name__)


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
        log.info("Task starting")

        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(UTC)
        task.agent_type = self.agent_type
        await db.commit()

        await event_bus.publish(
            "task.started",
            {"task_id": str(task.id), "mission_id": str(task.mission_id), "agent": self.name},
        )

        try:
            output = await self.run(task, context, db)

            task.status = TaskStatus.COMPLETED
            task.output_data = output
            task.completed_at = datetime.now(UTC)
            task.logs = task.logs + [
                {
                    "ts": datetime.now(UTC).isoformat(),
                    "level": "info",
                    "msg": f"Task completed by {self.name}",
                }
            ]
            await db.commit()

            await event_bus.publish(
                "task.completed",
                {"task_id": str(task.id), "mission_id": str(task.mission_id)},
            )
            log.info("Task completed")
            return output

        except Exception as exc:
            task.retry_count += 1
            if task.retry_count < task.max_retries:
                task.status = TaskStatus.RETRYING
                task.logs = task.logs + [
                    {
                        "ts": datetime.now(UTC).isoformat(),
                        "level": "warning",
                        "msg": f"Task retry {task.retry_count}/{task.max_retries}: {exc}",
                    }
                ]
                await db.commit()
                log.warning("Task retrying", retry=task.retry_count, error=str(exc))
                # Retry recursively (simple back-off)
                import asyncio

                await asyncio.sleep(2**task.retry_count)
                return await self.execute_task(task, context, db)
            else:
                task.status = TaskStatus.FAILED
                task.error = str(exc)
                task.completed_at = datetime.now(UTC)
                task.logs = task.logs + [
                    {
                        "ts": datetime.now(UTC).isoformat(),
                        "level": "error",
                        "msg": f"Task failed: {exc}",
                    }
                ]
                await db.commit()
                await event_bus.publish(
                    "task.failed",
                    {"task_id": str(task.id), "error": str(exc)},
                )
                log.error("Task failed", error=str(exc))
                raise
