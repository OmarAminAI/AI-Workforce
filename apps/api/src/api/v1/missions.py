"""Mission CRUD endpoints + mission execution trigger."""

import uuid
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.mission import Mission, MissionStatus
from src.runtime.engine import (
    ACTIVE_MISSION_STATUSES,
    TERMINAL_MISSION_STATUSES,
    RuntimeEngine,
    get_engine,
)
from src.schemas.mission import (
    MissionCreate,
    MissionListResponse,
    MissionResponse,
    MissionSummary,
    MissionUpdate,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("", response_model=MissionListResponse)
async def list_missions(
    db: AsyncSession = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status_filter: MissionStatus | None = Query(default=None, alias="status"),
) -> Any:
    """List missions with pagination and optional status filter."""
    query = select(Mission)
    if status_filter:
        query = query.where(Mission.status == status_filter)

    total_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(total_query)).scalar_one()

    query = query.order_by(Mission.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    missions = result.scalars().all()

    return MissionListResponse(
        items=[MissionSummary.model_validate(m) for m in missions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=MissionResponse, status_code=status.HTTP_201_CREATED)
async def create_mission(
    payload: MissionCreate,
    db: AsyncSession = Depends(get_db),
    engine: RuntimeEngine = Depends(get_engine),
) -> Any:
    """Persist a mission, then make a best-effort queue submission."""
    mission = Mission(**payload.model_dump())
    db.add(mission)
    await db.flush()
    await db.refresh(mission)
    await db.commit()

    logger.info("Mission created", mission_id=str(mission.id), title=mission.title)
    if await engine.submit_mission(str(mission.id)):
        await db.execute(
            update(Mission)
            .where(Mission.id == mission.id, Mission.status == MissionStatus.PENDING)
            .values(status=MissionStatus.QUEUED)
        )
        await db.commit()
        await db.refresh(mission)

    return MissionResponse.model_validate(mission)


@router.get("/{mission_id}", response_model=MissionResponse)
async def get_mission(
    mission_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Get a single mission by ID."""
    mission = await db.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    return MissionResponse.model_validate(mission)


@router.patch("/{mission_id}", response_model=MissionResponse)
async def update_mission(
    mission_id: uuid.UUID,
    payload: MissionUpdate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Partially update a mission's metadata."""
    mission = await db.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(mission, field, value)

    await db.flush()
    await db.refresh(mission)
    return MissionResponse.model_validate(mission)


@router.delete("/{mission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mission(
    mission_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a mission only after it has reached a terminal state."""
    mission = await db.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    if mission.status in ACTIVE_MISSION_STATUSES:
        raise HTTPException(status_code=409, detail="Cannot delete an active mission")
    await db.delete(mission)


@router.post("/{mission_id}/cancel", response_model=MissionResponse)
async def cancel_mission(
    mission_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    engine: RuntimeEngine = Depends(get_engine),
) -> Any:
    """Cancel a non-terminal mission."""
    mission = await db.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    if mission.status in TERMINAL_MISSION_STATUSES:
        raise HTTPException(status_code=409, detail="Mission is already terminal")

    await engine.cancel_mission(str(mission_id))
    await db.refresh(mission)
    return MissionResponse.model_validate(mission)
