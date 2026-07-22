import asyncio
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.agents.critic import CriticAgent
from src.agents.research import ResearchAgent
from src.agents.supervisor import SupervisorAgent, _get_agent_for_type
from src.agents.writer import WriterAgent
from src.models.mission import Mission
from src.models.task import Task, TaskStatus, TaskType


class RecordingEvents:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    async def publish(self, event: str, payload: dict[str, Any]) -> None:
        self.events.append((event, payload))


async def no_sleep(delay: float) -> None:
    del delay


async def create_task(session_factory, *, retries: int = 0, task_type=TaskType.RESEARCH) -> Task:
    async with session_factory() as db:
        mission = Mission(title="Mission", objective="A sufficiently long objective")
        db.add(mission)
        await db.flush()
        task = Task(
            mission_id=mission.id,
            name="task",
            task_type=task_type,
            max_retries=retries,
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)
        return task


class FlakyAgent(BaseAgent):
    name = "Flaky"
    agent_type = "test"

    def __init__(self, failures: int, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.failures = failures
        self.attempts = 0

    async def run(self, task: Task, context: dict[str, Any], db: AsyncSession) -> dict[str, Any]:
        del task, context, db
        self.attempts += 1
        if self.attempts <= self.failures:
            raise RuntimeError(f"failure {self.attempts}")
        return {"ok": True}


@pytest.mark.asyncio
async def test_retry_count_means_retries_after_initial_attempt(session_factory) -> None:
    task = await create_task(session_factory, retries=2)
    delays: list[float] = []

    async def sleeper(delay: float) -> None:
        delays.append(delay)

    events = RecordingEvents()
    agent = FlakyAgent(2, sleeper, events, lambda: datetime(2026, 1, 1, tzinfo=UTC))
    async with session_factory() as db:
        persisted = await db.get(Task, task.id)
        assert persisted is not None
        output = await agent.execute_task(persisted, {}, db)

    assert output == {"ok": True}
    assert agent.attempts == 3
    assert delays == [1, 2]
    assert [name for name, _ in events.events].count("task.started") == 3
    async with session_factory() as db:
        persisted = await db.get(Task, task.id)
        assert persisted is not None
        assert persisted.status == TaskStatus.COMPLETED
        assert persisted.retry_count == 2
        assert persisted.error is None


@pytest.mark.asyncio
async def test_exhausted_retry_persists_structured_failure(session_factory) -> None:
    task = await create_task(session_factory, retries=1)
    agent = FlakyAgent(3, no_sleep, RecordingEvents())
    async with session_factory() as db:
        persisted = await db.get(Task, task.id)
        assert persisted is not None
        with pytest.raises(RuntimeError, match="failure 2"):
            await agent.execute_task(persisted, {}, db)

    async with session_factory() as db:
        persisted = await db.get(Task, task.id)
        assert persisted is not None
        assert persisted.status == TaskStatus.FAILED
        assert persisted.error == "failure 2"
        assert persisted.logs[-1]["level"] == "error"


def test_agent_routing() -> None:
    assert isinstance(_get_agent_for_type(TaskType.RESEARCH), ResearchAgent)
    assert isinstance(_get_agent_for_type("write"), WriterAgent)
    assert isinstance(_get_agent_for_type(TaskType.REVIEW), CriticAgent)
    assert isinstance(_get_agent_for_type("future-agent"), ResearchAgent)


@pytest.mark.asyncio
async def test_supervisor_continues_unrelated_branch_and_skips_descendants(
    session_factory,
    monkeypatch,
) -> None:
    async with session_factory() as db:
        mission = Mission(title="Mission", objective="A sufficiently long objective")
        db.add(mission)
        await db.flush()
        failed = Task(mission_id=mission.id, name="failed", task_type=TaskType.RESEARCH, order=0)
        independent = Task(
            mission_id=mission.id,
            name="independent",
            task_type=TaskType.REVIEW,
            order=1,
        )
        db.add_all([failed, independent])
        await db.flush()
        descendant = Task(
            mission_id=mission.id,
            name="descendant",
            task_type=TaskType.WRITE,
            order=2,
            depends_on=[str(failed.id)],
        )
        db.add(descendant)
        await db.commit()
        mission_id = mission.id
        task_ids = [failed.id, independent.id, descendant.id]

    class RoutedAgent(BaseAgent):
        async def run(self, task, context, db):
            del context, db
            if task.task_type == TaskType.RESEARCH:
                raise RuntimeError("research failed")
            return {"task": task.name}

    monkeypatch.setattr(
        "src.agents.supervisor._get_agent_for_type",
        lambda task_type, sleeper, events, clock: RoutedAgent(sleeper, events, clock),
    )
    async with session_factory() as db:
        tasks = list((await db.execute(select(Task).order_by(Task.order))).scalars().all())

    summary = await SupervisorAgent(session_factory, no_sleep, RecordingEvents()).execute(
        mission_id, tasks
    )

    assert [failure.name for failure in summary.failures] == ["failed"]
    assert summary.outputs == {"independent": {"task": "independent"}}
    assert summary.skipped_task_ids == [task_ids[2]]
    async with session_factory() as db:
        descendant = await db.get(Task, task_ids[2])
        assert descendant is not None
        assert descendant.status == TaskStatus.SKIPPED
        assert "Dependency failed" in (descendant.error or "")


@pytest.mark.asyncio
async def test_parallel_tasks_receive_distinct_sessions(session_factory, monkeypatch) -> None:
    async with session_factory() as db:
        mission = Mission(title="Mission", objective="A sufficiently long objective")
        db.add(mission)
        await db.flush()
        db.add_all(
            [
                Task(mission_id=mission.id, name="one", order=0),
                Task(mission_id=mission.id, name="two", order=1),
            ]
        )
        await db.commit()
        mission_id = mission.id

    session_ids: set[int] = set()
    rendezvous = asyncio.Event()
    arrivals = 0

    class ProbeAgent(BaseAgent):
        async def run(self, task, context, db):
            nonlocal arrivals
            del task, context
            session_ids.add(id(db))
            arrivals += 1
            if arrivals == 2:
                rendezvous.set()
            await asyncio.wait_for(rendezvous.wait(), timeout=1)
            return {"ok": True}

    monkeypatch.setattr(
        "src.agents.supervisor._get_agent_for_type",
        lambda task_type, sleeper, events, clock: ProbeAgent(sleeper, events, clock),
    )
    async with session_factory() as db:
        tasks = list((await db.execute(select(Task).order_by(Task.order))).scalars().all())

    summary = await SupervisorAgent(session_factory, no_sleep, RecordingEvents()).execute(
        mission_id, tasks
    )
    assert len(summary.completed_task_ids) == 2
    assert len(session_ids) == 2
