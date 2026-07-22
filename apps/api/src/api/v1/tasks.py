"""Task endpoints — scoped under /missions/{mission_id}/tasks."""

import uuid
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.mission import Mission, MissionStatus
from src.models.task import Task
from src.schemas.task import TaskCreate, TaskResponse, TaskUpdate

logger = structlog.get_logger(__name__)
router = APIRouter()


async def _get_mission_or_404(mission_id: uuid.UUID, db: AsyncSession) -> Mission:
    mission = await db.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    return mission


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    mission_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Any:
    await _get_mission_or_404(mission_id, db)
    result = await db.execute(
        select(Task).where(Task.mission_id == mission_id).order_by(Task.order)
    )
    return [TaskResponse.model_validate(t) for t in result.scalars().all()]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    mission_id: uuid.UUID,
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    mission = await _get_mission_or_404(mission_id, db)
    if mission.status != MissionStatus.PENDING:
        raise HTTPException(status_code=409, detail="Mission task graph is immutable")
    task = Task(mission_id=mission_id, **payload.model_dump())
    db.add(task)
    await db.flush()
    await db.refresh(task)
    return TaskResponse.model_validate(task)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    mission_id: uuid.UUID,
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Any:
    await _get_mission_or_404(mission_id, db)
    task = await db.get(Task, task_id)
    if not task or task.mission_id != mission_id:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.model_validate(task)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    mission_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: TaskUpdate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    mission = await _get_mission_or_404(mission_id, db)
    if mission.status != MissionStatus.PENDING:
        raise HTTPException(status_code=409, detail="Mission task graph is immutable")
    task = await db.get(Task, task_id)
    if not task or task.mission_id != mission_id:
        raise HTTPException(status_code=404, detail="Task not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(task, field, value)

    await db.flush()
    await db.refresh(task)
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    mission_id: uuid.UUID,
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    mission = await _get_mission_or_404(mission_id, db)
    if mission.status != MissionStatus.PENDING:
        raise HTTPException(status_code=409, detail="Mission task graph is immutable")
    task = await db.get(Task, task_id)
    if not task or task.mission_id != mission_id:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.delete(task)
