"""Pydantic v2 schemas for Task."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from src.models.task import TaskStatus, TaskType


class TaskCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    task_type: TaskType = TaskType.CUSTOM
    agent_type: str | None = None
    depends_on: list[str] = Field(default_factory=list)
    order: int = 0
    max_retries: int = Field(default=3, ge=0, le=10)
    input_data: dict[str, Any] = Field(default_factory=dict)


class TaskUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None
    status: TaskStatus | None = None
    output_data: dict[str, Any] | None = None
    error: str | None = None


class TaskSummary(BaseModel):
    """Lightweight task for embedding in MissionResponse."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    task_type: TaskType
    status: TaskStatus
    agent_type: str | None
    depends_on: list[str]
    order: int
    retry_count: int
    error: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mission_id: uuid.UUID
    name: str
    description: str | None
    task_type: TaskType
    status: TaskStatus
    agent_type: str | None
    depends_on: list[str]
    order: int
    max_retries: int
    retry_count: int
    input_data: dict[str, Any]
    output_data: dict[str, Any] | None
    error: str | None
    token_usage: dict[str, Any]
    logs: list[Any]
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
