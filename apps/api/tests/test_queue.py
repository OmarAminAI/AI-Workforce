import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from src.models.mission import Mission, MissionStatus
from src.runtime import queue


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.deleted: list[str] = []
        self.written = asyncio.Event()

    async def set(self, key: str, value: str, ex: int) -> None:
        assert ex > 0
        self.values[key] = value
        self.written.set()

    async def delete(self, key: str) -> None:
        self.deleted.append(key)


@pytest.mark.asyncio
async def test_enqueue_reports_success_and_broker_failure(monkeypatch) -> None:
    calls: list[str] = []

    async def success(mission_id: str) -> None:
        calls.append(mission_id)

    monkeypatch.setattr(queue.execute_mission_job, "kiq", success)
    assert await queue.enqueue_mission("mission") is True
    assert calls == ["mission"]

    async def failure(mission_id: str) -> None:
        del mission_id
        raise ConnectionError("offline")

    monkeypatch.setattr(queue.execute_mission_job, "kiq", failure)
    assert await queue.enqueue_mission("mission") is False


@pytest.mark.asyncio
async def test_reconciler_queues_pending_and_stale_but_not_recent(
    session_factory,
    monkeypatch,
) -> None:
    now = datetime.now(UTC)
    async with session_factory() as db:
        pending = Mission(title="pending", objective="A sufficiently long objective")
        stale = Mission(
            title="stale",
            objective="A sufficiently long objective",
            status=MissionStatus.QUEUED,
            updated_at=now - timedelta(hours=1),
        )
        recent = Mission(
            title="recent",
            objective="A sufficiently long objective",
            status=MissionStatus.QUEUED,
            updated_at=now,
        )
        db.add_all([pending, stale, recent])
        await db.commit()
        pending_id = pending.id
        stale_id = stale.id

    deliveries: list[str] = []

    async def enqueue(mission_id: str) -> bool:
        deliveries.append(mission_id)
        return True

    monkeypatch.setattr(queue, "enqueue_mission", enqueue)
    assert await queue.reconcile_missions(session_factory) == 2
    assert set(deliveries) == {str(pending_id), str(stale_id)}
    async with session_factory() as db:
        persisted = await db.get(Mission, pending_id)
        assert persisted is not None
        assert persisted.status == MissionStatus.QUEUED


@pytest.mark.asyncio
async def test_reconciler_leaves_intent_pending_when_enqueue_fails(
    session_factory,
    monkeypatch,
) -> None:
    async with session_factory() as db:
        mission = Mission(title="pending", objective="A sufficiently long objective")
        db.add(mission)
        await db.commit()
        mission_id = mission.id

    async def reject(mission_id: str) -> bool:
        del mission_id
        return False

    monkeypatch.setattr(queue, "enqueue_mission", reject)
    assert await queue.reconcile_missions(session_factory) == 0
    async with session_factory() as db:
        persisted = await db.get(Mission, mission_id)
        assert persisted is not None
        assert persisted.status == MissionStatus.PENDING


@pytest.mark.asyncio
async def test_worker_heartbeat_lifecycle(monkeypatch) -> None:
    redis = FakeRedis()

    async def get_fake_redis() -> FakeRedis:
        return redis

    monkeypatch.setattr(queue, "get_redis", get_fake_redis)
    await queue.start_worker_heartbeat({})
    await asyncio.wait_for(redis.written.wait(), timeout=1)
    await queue.stop_worker_heartbeat({})
    assert queue.WORKER_HEARTBEAT_KEY in redis.values
    assert redis.deleted == [queue.WORKER_HEARTBEAT_KEY]


@pytest.mark.asyncio
async def test_worker_job_delegates_to_runtime(monkeypatch) -> None:
    calls: list[str] = []

    class Engine:
        async def execute_mission(self, mission_id: str) -> None:
            calls.append(mission_id)

    monkeypatch.setattr(queue, "get_engine", lambda: Engine())
    await queue.execute_mission_job.original_func("mission")
    assert calls == ["mission"]


@pytest.mark.asyncio
async def test_recovery_probe_is_side_effect_free() -> None:
    assert await queue.wake_recovery_scan.original_func() is None
