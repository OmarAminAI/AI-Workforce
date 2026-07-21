"""SupervisorAgent — orchestrates task execution across agent pool."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.models.task import Task, TaskType
from src.runtime.scheduler import TaskScheduler

if TYPE_CHECKING:
    from src.models.mission import Mission

logger = structlog.get_logger(__name__)


def _get_agent_for_type(task_type: TaskType | str) -> BaseAgent:
    """Route a task type to the correct agent."""
    from src.agents.critic import CriticAgent
    from src.agents.research import ResearchAgent
    from src.agents.writer import WriterAgent

    mapping: dict[str, BaseAgent] = {
        TaskType.RESEARCH.value: ResearchAgent(),
        TaskType.WRITE.value: WriterAgent(),
        TaskType.REVIEW.value: CriticAgent(),
    }
    return mapping.get(str(task_type), ResearchAgent())


class SupervisorAgent(BaseAgent):
    """
    Coordinates execution of all tasks in a mission using the TaskScheduler.

    Tasks within the same wave are executed concurrently.
    """

    name = "SupervisorAgent"
    agent_type = "supervisor"

    async def execute(
        self,
        mission: Mission,
        tasks: list[Task],
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Execute all tasks respecting the dependency graph."""
        scheduler = TaskScheduler()
        waves = scheduler.schedule(tasks)

        context: dict[str, Any] = {"mission_id": str(mission.id), "outputs": {}}

        for wave_idx, wave in enumerate(waves):
            logger.info(
                "Executing wave",
                wave=wave_idx + 1,
                total_waves=len(waves),
                tasks=[t.name for t in wave],
            )
            wave_results = await asyncio.gather(
                *[self._run_task(task, context, db) for task in wave],
                return_exceptions=True,
            )

            for task, result in zip(wave, wave_results, strict=False):
                if isinstance(result, Exception):
                    logger.error("Task failed in wave", task=task.name, error=str(result))
                else:
                    context["outputs"][task.name] = result

        return context["outputs"]

    async def _run_task(
        self, task: Task, context: dict[str, Any], db: AsyncSession
    ) -> dict[str, Any]:
        agent = _get_agent_for_type(task.task_type)
        return await agent.execute_task(task, context, db)

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        return {"status": "supervision handled by execute()"}
