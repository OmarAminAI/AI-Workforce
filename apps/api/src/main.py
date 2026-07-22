"""AI Workforce OS — FastAPI Application Entry Point."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.v1 import router as v1_router
from src.core.config import settings
from src.core.database import engine
from src.core.events import event_bus
from src.core.redis import close_redis
from src.runtime.engine import get_engine
from src.runtime.queue import broker, enqueue_mission, reconcile_missions

logger = structlog.get_logger(__name__)


async def _reconcile_loop() -> None:
    while True:
        try:
            queued = await reconcile_missions()
            if queued:
                logger.info("Reconciled stranded missions", count=queued)
        except Exception as exc:
            logger.warning("Mission reconciliation failed", error=str(exc))
        await asyncio.sleep(settings.queue_reconcile_interval)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown."""
    logger.info("Starting AI Workforce OS", version=settings.app_version, env=settings.app_env)

    # Connect event bus
    await event_bus.connect()
    logger.info("Event bus connected")

    await broker.startup()
    get_engine().set_enqueuer(enqueue_mission)
    reconcile_task = asyncio.create_task(_reconcile_loop())

    yield

    # Shutdown
    get_engine().set_enqueuer(None)
    reconcile_task.cancel()
    with suppress(asyncio.CancelledError):
        await reconcile_task
    await broker.shutdown()
    await event_bus.disconnect()
    await close_redis()
    await engine.dispose()
    logger.info("AI Workforce OS shut down gracefully")


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title="AI Workforce OS",
        description="Production-grade AI Agent Runtime Platform",
        version=settings.app_version,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(v1_router, prefix="/api/v1")

    @app.exception_handler(Exception)
    async def global_exception_handler(request: object, exc: Exception) -> JSONResponse:
        logger.error("Unhandled exception", error=str(exc), exc_info=True)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    return app


app = create_app()
