"""Tests for Mission CRUD endpoints."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.main import app
from src.models.mission import Mission, MissionStatus
from src.runtime.engine import RuntimeEngine, get_engine


class QuietEvents:
    async def publish(self, event: str, payload: dict[str, object]) -> None:
        del event, payload


@pytest.mark.asyncio
async def test_list_missions_empty(client: AsyncClient) -> None:
    response = await client.get("/api/v1/missions")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_create_mission(client: AsyncClient) -> None:
    payload = {
        "title": "Test Mission",
        "objective": "Research the impact of AI on software development",
        "priority": "high",
    }
    response = await client.post("/api/v1/missions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Mission"
    assert data["status"] == "pending"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_mission_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/missions/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_and_get_mission(client: AsyncClient) -> None:
    payload = {
        "title": "Research Mission",
        "objective": "Analyze trends in distributed systems",
        "priority": "medium",
    }
    create_resp = await client.post("/api/v1/missions", json=payload)
    assert create_resp.status_code == 201
    mission_id = create_resp.json()["id"]

    get_resp = await client.get(f"/api/v1/missions/{mission_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == mission_id


@pytest.mark.asyncio
async def test_update_mission(client: AsyncClient) -> None:
    payload = {
        "title": "Original Title",
        "objective": "Some research objective here",
    }
    create_resp = await client.post("/api/v1/missions", json=payload)
    mission_id = create_resp.json()["id"]

    update_resp = await client.patch(
        f"/api/v1/missions/{mission_id}",
        json={"title": "Updated Title"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Updated Title"


@pytest.mark.asyncio
async def test_status_filter_and_pagination_validation(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/missions?status=not-real")).status_code == 422
    assert (await client.get("/api/v1/missions?page=0")).status_code == 422
    assert (await client.get("/api/v1/missions?page_size=101")).status_code == 422


@pytest.mark.asyncio
async def test_queue_success_returns_queued(
    client: AsyncClient,
    session_factory,
) -> None:
    engine = RuntimeEngine(session_factory, QuietEvents())

    async def enqueue(mission_id: str) -> bool:
        assert mission_id
        return True

    engine.set_enqueuer(enqueue)
    app.dependency_overrides[get_engine] = lambda: engine
    response = await client.post(
        "/api/v1/missions",
        json={"title": "Queued", "objective": "A sufficiently long queue objective"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "queued"


@pytest.mark.asyncio
async def test_queue_outage_preserves_pending(
    client: AsyncClient,
    session_factory,
) -> None:
    engine = RuntimeEngine(session_factory, QuietEvents())

    async def unavailable(mission_id: str) -> bool:
        del mission_id
        raise ConnectionError("redis offline")

    engine.set_enqueuer(unavailable)
    app.dependency_overrides[get_engine] = lambda: engine
    response = await client.post(
        "/api/v1/missions",
        json={"title": "Pending", "objective": "A sufficiently long outage objective"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"


@pytest.mark.asyncio
async def test_active_delete_conflict_and_terminal_delete(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    created = await client.post(
        "/api/v1/missions",
        json={"title": "Delete", "objective": "A sufficiently long delete objective"},
    )
    mission_id = created.json()["id"]
    assert (await client.delete(f"/api/v1/missions/{mission_id}")).status_code == 409

    mission = await db_session.get(Mission, uuid.UUID(mission_id))
    assert mission is not None
    mission.status = MissionStatus.FAILED
    await db_session.commit()
    assert (await client.delete(f"/api/v1/missions/{mission_id}")).status_code == 204


@pytest.mark.asyncio
async def test_cancel_active_and_reject_terminal(
    client: AsyncClient,
    session_factory,
) -> None:
    engine = RuntimeEngine(session_factory, QuietEvents())
    app.dependency_overrides[get_engine] = lambda: engine
    created = await client.post(
        "/api/v1/missions",
        json={"title": "Cancel", "objective": "A sufficiently long cancel objective"},
    )
    mission_id = created.json()["id"]

    cancelled = await client.post(f"/api/v1/missions/{mission_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert (await client.post(f"/api/v1/missions/{mission_id}/cancel")).status_code == 409


@pytest.mark.asyncio
async def test_update_and_delete_missing_mission(client: AsyncClient) -> None:
    missing = "00000000-0000-0000-0000-000000000000"
    response = await client.patch(f"/api/v1/missions/{missing}", json={"title": "x"})
    assert response.status_code == 404
    assert (await client.delete(f"/api/v1/missions/{missing}")).status_code == 404
    assert (await client.post(f"/api/v1/missions/{missing}/cancel")).status_code == 404
