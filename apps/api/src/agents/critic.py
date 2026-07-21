"""CriticAgent — evaluates output quality and assigns confidence scores."""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent
from src.models.task import Task

logger = structlog.get_logger(__name__)


class CriticAgent(BaseAgent):
    """
    Reviews and scores mission outputs.

    Phase I: Heuristic scoring based on output completeness.
    Phase II: Will use an LLM to produce structured critique and confidence scores.
    """

    name = "CriticAgent"
    agent_type = "critic"

    async def run(
        self,
        task: Task,
        context: dict[str, Any],
        db: AsyncSession,
    ) -> dict[str, Any]:
        outputs = context.get("outputs", {})
        logger.info("CriticAgent reviewing outputs")

        await asyncio.sleep(0.3)

        # Heuristic scoring
        score = self._score_outputs(outputs)

        critique = {
            "confidence_score": score,
            "quality_assessment": self._quality_label(score),
            "checks": {
                "has_research": "research" in outputs,
                "has_written_content": "write" in outputs,
                "research_has_findings": bool(outputs.get("research", {}).get("findings")),
            },
            "recommendations": (
                [] if score >= 0.8 else ["Improve research depth", "Expand written content"]
            ),
            "agent": self.name,
        }

        # Persist confidence score on the mission
        from sqlalchemy import update

        from src.models.mission import Mission

        await db.execute(
            update(Mission).where(Mission.id == task.mission_id).values(confidence_score=score)
        )
        await db.commit()

        return critique

    def _score_outputs(self, outputs: dict[str, Any]) -> float:
        score = 0.5  # baseline
        if "research" in outputs:
            score += 0.2
        if "write" in outputs:
            score += 0.2
        if outputs.get("research", {}).get("findings"):
            score += 0.1
        return round(min(score, 1.0), 3)

    def _quality_label(self, score: float) -> str:
        if score >= 0.9:
            return "excellent"
        if score >= 0.75:
            return "good"
        if score >= 0.5:
            return "acceptable"
        return "needs_improvement"
