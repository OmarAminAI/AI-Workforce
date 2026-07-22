import uuid
from typing import Any

import pytest
from sqlalchemy import select

from src.agents.planner import PlannerAgent
from src.models.mission import Mission, MissionStatus
from src.models.task import Task, TaskStatus
from src.runtime.engine import RuntimeEngine


class RecordingEvents:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    async def connect(self) -> None:
        return None

    async def disconnect(self) -> None:
        return None

    async def publish(self, event: str, payload: dict[str, Any]) -> None:
        self.events.append((event, payload))


async def no_sleep(delay: float) -> None:
    del delay


async def create_mission(session_factory, status=MissionStatus.PENDING) -> uuid.UUID:
    async with session_factory() as db:
        mission = Mission(
            title="Runtime mission",
            objective="Research and write a sufficiently detailed runtime report",
            status=status,
        )
        db.add(mission)
        await db.commit()
        return mission.id


@pytest.mark.asyncio
async def test_runtime_success_persists_result_confidence_and_three_tasks(session_factory) -> None:
    mission_id = await create_mission(session_factory)
    events = RecordingEvents()
    engine = RuntimeEngine(session_factory, events, no_sleep)

    result = await engine.execute_mission(str(mission_id))

    assert result is not None
    assert set(result["task_outputs"]) == {"research", "write", "review"}
    assert len(result["completed_task_ids"]) == 3
    assert result["failed_tasks"] == []
    async with session_factory() as db:
        mission = await db.get(Mission, mission_id)
        tasks = list(
            (
                await db.execute(
                    select(Task).where(Task.mission_id == mission_id).order_by(Task.order)
                )
            )
            .scalars()
            .all()
        )
        assert mission is not None
        assert mission.status == MissionStatus.COMPLETED
        assert mission.confidence_score == 1.0
        assert mission.result == result
        assert len(tasks) == 3
        assert all(task.status == TaskStatus.COMPLETED for task in tasks)
    assert any(name == "mission.completed" for name, _ in events.events)


@pytest.mark.asyncio
async def test_task_failure_yields_failed_mission_partial_output_and_skip(
    session_factory,
    monkeypatch,
) -> None:
    mission_id = await create_mission(session_factory)

    async def fail_writer(self, task, context, db):
        del self, task, context, db
        raise RuntimeError("forced writer failure")

    monkeypatch.setattr("src.agents.writer.WriterAgent.run", fail_writer)
    engine = RuntimeEngine(session_factory, RecordingEvents(), no_sleep)
    result = await engine.execute_mission(str(mission_id))

    assert result is not None
    assert set(result["task_outputs"]) == {"research"}
    assert result["failed_tasks"][0]["name"] == "write"
    assert len(result["skipped_task_ids"]) == 1
    async with session_factory() as db:
        mission = await db.get(Mission, mission_id)
        assert mission is not None
        assert mission.status == MissionStatus.FAILED
        assert "forced writer failure" in (mission.error or "")
        tasks = list((await db.execute(select(Task).order_by(Task.order))).scalars().all())
        assert [task.status for task in tasks] == [
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.SKIPPED,
        ]


@pytest.mark.asyncio
async def test_restart_reuses_graph_retains_completed_and_resets_interrupted(
    session_factory,
) -> None:
    mission_id = await create_mission(session_factory, MissionStatus.RUNNING)
    async with session_factory() as db:
        mission = await db.get(Mission, mission_id)
        assert mission is not None
        tasks = await PlannerAgent(no_sleep, RecordingEvents()).plan(mission, db)
        tasks[0].status = TaskStatus.COMPLETED
        tasks[0].output_data = {"summary": "retained", "findings": []}
        tasks[1].status = TaskStatus.RUNNING
        await db.commit()
        original_ids = [task.id for task in tasks]

    result = await RuntimeEngine(session_factory, RecordingEvents(), no_sleep).execute_mission(
        str(mission_id)
    )
    assert result is not None
    assert result["task_outputs"]["research"]["summary"] == "retained"
    async with session_factory() as db:
        tasks = list((await db.execute(select(Task).order_by(Task.order))).scalars().all())
        assert [task.id for task in tasks] == original_ids
        assert all(task.status == TaskStatus.COMPLETED for task in tasks)


@pytest.mark.asyncio
async def test_cancelled_and_terminal_deliveries_are_noops(session_factory) -> None:
    mission_id = await create_mission(session_factory, MissionStatus.QUEUED)
    engine = RuntimeEngine(session_factory, RecordingEvents(), no_sleep)
    await engine.cancel_mission(str(mission_id))
    assert await engine.execute_mission(str(mission_id)) is None
    async with session_factory() as db:
        mission = await db.get(Mission, mission_id)
        assert mission is not None
        assert mission.status == MissionStatus.CANCELLED
        assert mission.completed_at is not None


@pytest.mark.asyncio
async def test_duplicate_delivery_lock_and_invalid_transition(session_factory) -> None:
    mission_id = await create_mission(session_factory)
    engine = RuntimeEngine(session_factory, RecordingEvents(), no_sleep)
    first = engine._mission_lock(mission_id)
    assert await first.__aenter__() is True
    second = engine._mission_lock(mission_id)
    assert await second.__aenter__() is False
    await second.__aexit__(None, None, None)
    await first.__aexit__(None, None, None)

    with pytest.raises(ValueError, match="Invalid mission transition"):
        await engine._transition(mission_id, MissionStatus.RUNNING)


@pytest.mark.asyncio
async def test_missing_mission_and_broker_injection_fail_safely(session_factory) -> None:
    engine = RuntimeEngine(session_factory, RecordingEvents(), no_sleep)
    assert await engine.execute_mission(str(uuid.uuid4())) is None
    assert await engine.submit_mission(str(uuid.uuid4())) is False

    async def broken(mission_id: str) -> bool:
        del mission_id
        raise ConnectionError("offline")

    engine.set_enqueuer(broken)
    assert await engine.submit_mission(str(uuid.uuid4())) is False
