import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.mission import Mission, MissionStatus


async def create_mission(client: AsyncClient) -> str:
    response = await client.post(
        "/api/v1/missions",
        json={"title": "Tasks", "objective": "A sufficiently long task CRUD objective"},
    )
    return response.json()["id"]


@pytest.mark.asyncio
async def test_task_crud(client: AsyncClient) -> None:
    mission_id = await create_mission(client)
    created = await client.post(
        f"/api/v1/missions/{mission_id}/tasks",
        json={"name": "research", "task_type": "research", "max_retries": 2},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    listed = await client.get(f"/api/v1/missions/{mission_id}/tasks")
    assert [task["id"] for task in listed.json()] == [task_id]
    assert (await client.get(f"/api/v1/missions/{mission_id}/tasks/{task_id}")).status_code == 200

    updated = await client.patch(
        f"/api/v1/missions/{mission_id}/tasks/{task_id}",
        json={"name": "updated"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "updated"
    response = await client.delete(f"/api/v1/missions/{mission_id}/tasks/{task_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_task_missing_and_mission_missing(client: AsyncClient) -> None:
    missing = "00000000-0000-0000-0000-000000000000"
    assert (await client.get(f"/api/v1/missions/{missing}/tasks")).status_code == 404
    mission_id = await create_mission(client)
    assert (await client.get(f"/api/v1/missions/{mission_id}/tasks/{missing}")).status_code == 404
    assert (
        await client.patch(f"/api/v1/missions/{mission_id}/tasks/{missing}", json={"name": "x"})
    ).status_code == 404
    response = await client.delete(f"/api/v1/missions/{mission_id}/tasks/{missing}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_task_writes_conflict_after_queueing(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    mission_id = await create_mission(client)
    created = await client.post(
        f"/api/v1/missions/{mission_id}/tasks",
        json={"name": "research"},
    )
    task_id = created.json()["id"]
    mission = await db_session.get(Mission, uuid.UUID(mission_id))
    assert mission is not None
    mission.status = MissionStatus.QUEUED
    await db_session.commit()

    assert (
        await client.post(f"/api/v1/missions/{mission_id}/tasks", json={"name": "late"})
    ).status_code == 409
    assert (
        await client.patch(f"/api/v1/missions/{mission_id}/tasks/{task_id}", json={"name": "late"})
    ).status_code == 409
    response = await client.delete(f"/api/v1/missions/{mission_id}/tasks/{task_id}")
    assert response.status_code == 409
