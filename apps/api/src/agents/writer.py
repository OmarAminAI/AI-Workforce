"""WriterAgent — synthesizes research into structured output."""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.models.task import Task

logger = structlog.get_logger(__name__)


class WriterAgent(BaseAgent):
    """
    Synthesizes gathered research into a structured document.

    Phase I: Returns a formatted mock document.
    Phase II: Will use an LLM to generate high-quality content.
    """

    name = "WriterAgent"
    agent_type = "writer"

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        research_output = context.get("outputs", {}).get("research", {})
        logger.info("WriterAgent running")

        await asyncio.sleep(0.5)

        return {
            "title": "Mission Report (Phase I Stub)",
            "sections": [
                {
                    "heading": "Executive Summary",
                    "content": "This document was synthesized by the WriterAgent.",
                },
                {
                    "heading": "Research Summary",
                    "content": research_output.get("summary", "No research data available."),
                },
                {
                    "heading": "Findings",
                    "content": [f["snippet"] for f in research_output.get("findings", [])],
                },
                {
                    "heading": "Next Steps",
                    "content": "Phase II will produce LLM-generated content here.",
                },
            ],
            "word_count": 120,
            "agent": self.name,
        }
