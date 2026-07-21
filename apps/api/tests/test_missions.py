"""Tests for Mission CRUD endpoints."""

import pytest
from httpx import AsyncClient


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
