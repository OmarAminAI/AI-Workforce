"""In-process Event Bus backed by Redis Pub/Sub."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any

import structlog

from src.core.config import settings

logger = structlog.get_logger(__name__)

EventHandler = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


class EventBus:
    """
    Lightweight async event bus with in-process handlers and optional
    Redis pub/sub for cross-process delivery (future use).
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._redis: Any = None

    async def connect(self) -> None:
        """Connect to Redis (non-fatal if unavailable)."""
        try:
            import redis.asyncio as aioredis

            self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)
            await self._redis.ping()
            logger.info("EventBus connected to Redis")
        except Exception as exc:
            logger.warning("EventBus Redis unavailable, falling back to in-process", error=str(exc))
            self._redis = None

    async def disconnect(self) -> None:
        if self._redis:
            await self._redis.aclose()

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """Register a local async handler for an event type."""
        self._handlers[event_type].append(handler)
        logger.debug("EventBus handler registered", event_type=event_type)

    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        """Publish an event to all local handlers (and Redis if connected)."""
        event = {"type": event_type, **payload}
        logger.debug("EventBus publishing", event_type=event_type)

        # Local delivery
        handlers = self._handlers.get(event_type, [])
        tasks = [asyncio.create_task(h(event)) for h in handlers]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        # Redis delivery (fire-and-forget)
        if self._redis:
            try:
                import json

                await self._redis.publish(f"workforce:{event_type}", json.dumps(event))
            except Exception as exc:
                logger.warning("EventBus Redis publish failed", error=str(exc))


# Global singleton
event_bus = EventBus()
