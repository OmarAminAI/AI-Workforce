"""API v1 router aggregation."""

from fastapi import APIRouter

from src.api.v1.health import router as health_router
from src.api.v1.missions import router as missions_router
from src.api.v1.tasks import router as tasks_router

router = APIRouter()
router.include_router(health_router, tags=["Health"])
router.include_router(missions_router, prefix="/missions", tags=["Missions"])
router.include_router(tasks_router, prefix="/missions/{mission_id}/tasks", tags=["Tasks"])
