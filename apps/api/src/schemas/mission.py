"""Pydantic v2 schemas for Mission."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from src.models.mission import MissionPriority, MissionStatus


class MissionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    objective: str = Field(..., min_length=10)
    priority: MissionPriority = MissionPriority.MEDIUM
    llm_provider: str | None = None
    llm_model: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class MissionUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = None
    objective: str | None = None
    priority: MissionPriority | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    config: dict[str, Any] | None = None


class TaskFailure(BaseModel):
    task_id: uuid.UUID
    name: str
    error: str


class MissionResult(BaseModel):
    """Stable mission result envelope; defaults preserve legacy rows."""

    task_outputs: dict[str, dict[str, Any]] = Field(default_factory=dict)
    completed_task_ids: list[uuid.UUID] = Field(default_factory=list)
    failed_tasks: list[TaskFailure] = Field(default_factory=list)
    skipped_task_ids: list[uuid.UUID] = Field(default_factory=list)


class MissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    objective: str
    status: MissionStatus
    priority: MissionPriority
    llm_provider: str | None
    llm_model: str | None
    config: dict[str, Any]
    result: MissionResult | None
    error: str | None
    confidence_score: float | None
    token_usage: dict[str, Any]
    cost_usd: float | None
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    tasks: list["TaskSummary"] = Field(default_factory=list)


class MissionSummary(BaseModel):
    """Lightweight mission representation for list endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    status: MissionStatus
    priority: MissionPriority
    confidence_score: float | None
    cost_usd: float | None
    created_at: datetime
    completed_at: datetime | None


class MissionListResponse(BaseModel):
    items: list[MissionSummary]
    total: int
    page: int
    page_size: int


# Avoid circular import
from src.schemas.task import TaskSummary  # noqa: E402

MissionResponse.model_rebuild()
