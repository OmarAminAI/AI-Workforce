"""ResearchAgent — gathers information for a task objective."""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.models.task import Task

logger = structlog.get_logger(__name__)


class ResearchAgent(BaseAgent):
    """
    Performs research for a given query.

    Phase I: Returns structured mock results.
    Phase II: Will integrate web search, RAG retrieval, and MCP tools.
    """

    name = "ResearchAgent"
    agent_type = "research"

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        query = task.input_data.get("query", task.description or "")
        logger.info("ResearchAgent running", query=query[:80])

        # Phase I stub — simulates latency and returns mock data
        await asyncio.sleep(0.5)

        return {
            "query": query,
            "findings": [
                {
                    "source": "stub://research",
                    "title": f"Research findings for: {query[:60]}",
                    "snippet": (
                        "This is a Phase I stub. Phase II will perform real research "
                        "using web search, Qdrant RAG, and MCP tool integrations."
                    ),
                    "relevance": 0.95,
                }
            ],
            "summary": f"Stub research completed for objective: {query[:100]}",
            "agent": self.name,
        }
