import uuid

import pytest

from src.models.task import Task
from src.runtime.scheduler import TaskScheduler


def make_task(name: str, order: int, dependencies: list[str] | None = None) -> Task:
    return Task(
        id=uuid.uuid4(),
        mission_id=uuid.uuid4(),
        name=name,
        order=order,
        depends_on=dependencies or [],
    )


def test_scheduler_builds_deterministic_parallel_waves() -> None:
    first = make_task("first", 1)
    second = make_task("second", 0)
    final = make_task("final", 2, [str(first.id), str(second.id)])

    waves = TaskScheduler().schedule([final, first, second])

    assert [[task.name for task in wave] for wave in waves] == [
        ["second", "first"],
        ["final"],
    ]


@pytest.mark.parametrize("malformation", ["unknown", "self", "duplicate", "cycle"])
def test_scheduler_rejects_malformed_graphs(malformation: str) -> None:
    first = make_task("first", 0)
    second = make_task("second", 1)
    tasks = [first, second]
    if malformation == "unknown":
        second.depends_on = [str(uuid.uuid4())]
    elif malformation == "self":
        second.depends_on = [str(second.id)]
    elif malformation == "duplicate":
        second.id = first.id
    else:
        first.depends_on = [str(second.id)]
        second.depends_on = [str(first.id)]

    with pytest.raises(ValueError):
        TaskScheduler().schedule(tasks)


def test_scheduler_accepts_empty_graph() -> None:
    assert TaskScheduler().schedule([]) == []
