"""SupervisorAgent — dependency-aware execution across isolated DB sessions."""

from __future__ import annotations

import asyncio
import copy
import uuid
from dataclasses import dataclass, field
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.agents.base import BaseAgent, ClockCallable, SleepCallable, utc_now
from src.core.events import EventBus, event_bus
from src.models.mission import Mission, MissionStatus
from src.models.task import Task, TaskStatus, TaskType
from src.runtime.scheduler import TaskScheduler

logger = structlog.get_logger(__name__)


class MissionCancelledError(Exception):
    """Raised when cooperative cancellation is observed."""


@dataclass(slots=True)
class TaskFailureRecord:
    task_id: uuid.UUID
    name: str
    error: str


@dataclass(slots=True)
class ExecutionSummary:
    outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    completed_task_ids: list[uuid.UUID] = field(default_factory=list)
    failures: list[TaskFailureRecord] = field(default_factory=list)
    skipped_task_ids: list[uuid.UUID] = field(default_factory=list)


def _get_agent_for_type(
    task_type: TaskType | str,
    sleeper: SleepCallable = asyncio.sleep,
    events: EventBus = event_bus,
    clock: ClockCallable = utc_now,
) -> BaseAgent:
    """Route a persisted task type to the correct agent."""
    from src.agents.critic import CriticAgent
    from src.agents.research import ResearchAgent
    from src.agents.writer import WriterAgent

    mapping: dict[str, BaseAgent] = {
        TaskType.RESEARCH.value: ResearchAgent(sleeper, events, clock),
        TaskType.WRITE.value: WriterAgent(sleeper, events, clock),
        TaskType.REVIEW.value: CriticAgent(sleeper, events, clock),
    }
    task_type_value = task_type.value if isinstance(task_type, TaskType) else task_type
    return mapping.get(task_type_value, ResearchAgent(sleeper, events, clock))


class SupervisorAgent(BaseAgent):
    """Execute task waves without sharing mutable sessions between tasks."""

    name = "SupervisorAgent"
    agent_type = "supervisor"

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        sleeper: SleepCallable = asyncio.sleep,
        events: EventBus = event_bus,
        clock: ClockCallable = utc_now,
    ) -> None:
        super().__init__(sleeper, events, clock)
        self._session_factory = session_factory

    async def execute(
        self,
        mission_id: uuid.UUID,
        tasks: list[Task],
    ) -> ExecutionSummary:
        """Execute all valid branches and retain partial results on failure."""
        waves = TaskScheduler().schedule(tasks)
        summary = ExecutionSummary()
        failed_or_skipped: set[str] = set()

        for task in tasks:
            if task.status == TaskStatus.COMPLETED and task.output_data is not None:
                summary.outputs[task.name] = task.output_data
                summary.completed_task_ids.append(task.id)
            elif task.status == TaskStatus.FAILED:
                failed_or_skipped.add(str(task.id))
                summary.failures.append(
                    TaskFailureRecord(task.id, task.name, task.error or "Task previously failed")
                )
            elif task.status == TaskStatus.SKIPPED:
                failed_or_skipped.add(str(task.id))
                summary.skipped_task_ids.append(task.id)

        for wave_index, wave in enumerate(waves):
            await self._raise_if_cancelled(mission_id)
            runnable: list[Task] = []

            for task in wave:
                if task.status in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.SKIPPED}:
                    continue
                failed_dependencies = [
                    dependency
                    for dependency in task.depends_on
                    if str(dependency) in failed_or_skipped
                ]
                if failed_dependencies:
                    await self._mark_skipped(task.id, failed_dependencies)
                    failed_or_skipped.add(str(task.id))
                    summary.skipped_task_ids.append(task.id)
                    continue
                runnable.append(task)

            if not runnable:
                continue

            logger.info(
                "Executing wave",
                wave=wave_index + 1,
                total_waves=len(waves),
                tasks=[task.name for task in runnable],
            )
            context = {
                "mission_id": str(mission_id),
                "outputs": copy.deepcopy(summary.outputs),
            }
            results = await asyncio.gather(
                *(self._run_task(task.id, context) for task in runnable),
                return_exceptions=True,
            )

            for task, result in zip(runnable, results, strict=True):
                if isinstance(result, BaseException):
                    error = str(result) or result.__class__.__name__
                    failed_or_skipped.add(str(task.id))
                    summary.failures.append(TaskFailureRecord(task.id, task.name, error))
                    logger.error("Task failed in wave", task=task.name, error=error)
                else:
                    summary.outputs[task.name] = result
                    summary.completed_task_ids.append(task.id)

        return summary

    async def _run_task(
        self,
        task_id: uuid.UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        async with self._session_factory() as db:
            task = await db.get(Task, task_id)
            if task is None:
                raise ValueError(f"Task {task_id} disappeared before execution")
            agent = _get_agent_for_type(
                task.task_type,
                self._sleep,
                self._events,
                self._clock,
            )
            return await agent.execute_task(task, copy.deepcopy(context), db)

    async def _mark_skipped(self, task_id: uuid.UUID, dependencies: list[str]) -> None:
        async with self._session_factory() as db:
            task = await db.get(Task, task_id)
            if task is None:
                return
            task.status = TaskStatus.SKIPPED
            task.error = f"Dependency failed or was skipped: {', '.join(dependencies)}"
            await db.commit()

    async def _raise_if_cancelled(self, mission_id: uuid.UUID) -> None:
        async with self._session_factory() as db:
            mission = await db.get(Mission, mission_id)
            if mission is not None and mission.status == MissionStatus.CANCELLED:
                raise MissionCancelledError(str(mission_id))

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        return {"status": "supervision handled by execute()"}
