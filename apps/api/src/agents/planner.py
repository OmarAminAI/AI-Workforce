"""PlannerAgent — decomposes a mission objective into a task graph."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.models.task import Task, TaskType

if TYPE_CHECKING:
    from src.models.mission import Mission

logger = structlog.get_logger(__name__)


class PlannerAgent(BaseAgent):
    """
    Decomposes a mission's objective into a structured task graph.

    In Phase I this uses a heuristic decomposition. Phase II will wire in
    an LLM to dynamically generate the task graph via LangGraph.
    """

    name = "PlannerAgent"
    agent_type = "planner"

    async def plan(self, mission: Mission, db: AsyncSession) -> list[Task]:
        """
        Generate a task graph for the given mission.
        Returns persisted Task objects ready for scheduling.
        """
        logger.info("Planning mission", mission_id=str(mission.id), objective=mission.objective)

        existing = list(
            (
                await db.execute(
                    select(Task).where(Task.mission_id == mission.id).order_by(Task.order, Task.id)
                )
            )
            .scalars()
            .all()
        )
        if existing:
            logger.info(
                "Reusing existing mission plan",
                mission_id=str(mission.id),
                task_count=len(existing),
            )
            return existing

        task_specs = self._decompose(mission.objective)

        tasks: list[Task] = []
        id_map: dict[str, uuid.UUID] = {}

        for i, spec in enumerate(task_specs):
            task = Task(
                mission_id=mission.id,
                name=spec["name"],
                description=spec["description"],
                task_type=spec["task_type"],
                agent_type=spec["agent_type"],
                order=i,
                input_data={"objective": mission.objective, **spec.get("input", {})},
                depends_on=[str(id_map[dep]) for dep in spec.get("depends", []) if dep in id_map],
                max_retries=3,
            )
            db.add(task)
            await db.flush()
            await db.refresh(task)
            id_map[spec["name"]] = task.id
            tasks.append(task)
            # Update depends_on with actual UUIDs (already set via loop above)

        await db.flush()
        logger.info("Mission plan created", mission_id=str(mission.id), task_count=len(tasks))
        return tasks

    def _decompose(self, objective: str) -> list[dict[str, Any]]:
        """
        Heuristic decomposition into a canonical research-write-review pipeline.
        Phase II will replace this with an LLM call.
        """
        return [
            {
                "name": "research",
                "description": f"Gather information needed to accomplish: {objective}",
                "task_type": TaskType.RESEARCH,
                "agent_type": "research",
                "depends": [],
                "input": {"query": objective},
            },
            {
                "name": "write",
                "description": "Synthesize gathered research into a structured output",
                "task_type": TaskType.WRITE,
                "agent_type": "writer",
                "depends": ["research"],
                "input": {},
            },
            {
                "name": "review",
                "description": "Review and score the output for quality and correctness",
                "task_type": TaskType.REVIEW,
                "agent_type": "critic",
                "depends": ["write"],
                "input": {},
            },
        ]

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        """BaseAgent.run implementation — planning happens in plan(), not here."""
        return {"status": "planning delegated to plan()"}
