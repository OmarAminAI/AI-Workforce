"""Task Scheduler — determines execution order from dependency graph."""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from src.models.task import Task

logger = structlog.get_logger(__name__)


class TaskScheduler:
    """
    Topological-sort based scheduler.

    Accepts a list of Task objects with `depends_on` fields (list of task IDs)
    and returns a sequence of execution waves — tasks within the same wave
    can be run concurrently.
    """

    def schedule(self, tasks: list[Task]) -> list[list[Task]]:
        """
        Returns a list of waves. Each wave is a list of tasks that can run in parallel.
        Raises ValueError if a cycle is detected.
        """
        ids = [str(task.id) for task in tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate task IDs in dependency graph")

        id_map: dict[str, Task] = {str(t.id): t for t in tasks}
        in_degree: dict[str, int] = {str(t.id): 0 for t in tasks}
        dependents: dict[str, list[str]] = defaultdict(list)

        for task in tasks:
            for dep_id in task.depends_on:
                dep_id_str = str(dep_id)
                if dep_id_str == str(task.id):
                    raise ValueError(f"Task {task.id} cannot depend on itself")
                if dep_id_str not in id_map:
                    raise ValueError(f"Task {task.id} has unknown dependency {dep_id_str}")
                in_degree[str(task.id)] += 1
                dependents[dep_id_str].append(str(task.id))

        # BFS / Kahn's algorithm
        def sort_key(task_id: str) -> tuple[int, str]:
            task = id_map[task_id]
            return (task.order, task_id)

        queue = sorted((tid for tid, deg in in_degree.items() if deg == 0), key=sort_key)
        waves: list[list[Task]] = []

        while queue:
            wave_ids = queue
            queue = []
            waves.append([id_map[tid] for tid in wave_ids])

            for tid in wave_ids:
                for dep in dependents[tid]:
                    in_degree[dep] -= 1
                    if in_degree[dep] == 0:
                        queue.append(dep)
            queue.sort(key=sort_key)

        if sum(len(w) for w in waves) < len(tasks):
            raise ValueError("Cycle detected in task dependency graph")

        logger.info(
            "Task schedule computed",
            total_tasks=len(tasks),
            waves=len(waves),
        )
        return waves
