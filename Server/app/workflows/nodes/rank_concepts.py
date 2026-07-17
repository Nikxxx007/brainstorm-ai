import json
import logging
import uuid
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Concept
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class ConceptRanking(BaseModel):
    concept_id: str | None = None
    title: str
    rank: int = Field(ge=1)
    score: float = Field(ge=0, le=5)
    reason: str = ""


class RankedConceptsOutput(BaseModel):
    ranked_concepts: list[ConceptRanking]


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "rank_concepts"
    concepts = state.get("concepts", [])
    if not concepts:
        state["concept_rankings"] = []
        return state

    output = await llm_service.generate_structured(
        system_prompt=(
            "Rank generated creative concepts for this workflow mode. "
            "Prefer concepts that best satisfy the mode quality criteria, user intent, "
            "available local context, and web research if present. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(state['mode_config'], ensure_ascii=False)}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            f"Extracted intent:\n{json.dumps(state['extracted_intent'], ensure_ascii=False)}\n\n"
            f"Local context summary:\n{state['context_summary'] or 'No local context retrieved.'}\n\n"
            f"Web research summary:\n{state['web_research_summary'] or 'No web research used.'}\n\n"
            f"Concepts:\n{json.dumps(concepts, ensure_ascii=False)}\n\n"
            "Rank every concept. Use concept_id when available."
        ),
        output_schema=RankedConceptsOutput,
    )

    rankings = _normalize_rankings(output.ranked_concepts, concepts)
    await _persist_rankings(session, state["run_id"], rankings)
    state["concept_rankings"] = rankings
    state["concepts"] = _apply_rankings(concepts, rankings)

    logger.info("rank_concepts complete run_id=%s count=%d", state["run_id"], len(rankings))
    return state


def _normalize_rankings(
    rankings: list[ConceptRanking],
    concepts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_id = {concept.get("id"): concept for concept in concepts if concept.get("id")}
    used_ids = set()
    normalized = []

    for ranking in sorted(rankings, key=lambda item: item.rank):
        concept_id = ranking.concept_id
        if concept_id not in by_id:
            concept_id = _find_concept_id_by_title(ranking.title, concepts)
        if not concept_id or concept_id in used_ids:
            continue
        used_ids.add(concept_id)
        normalized.append(
            {
                "concept_id": concept_id,
                "title": by_id[concept_id].get("title", ranking.title),
                "rank": len(normalized) + 1,
                "score": ranking.score,
                "reason": ranking.reason,
            }
        )

    for concept in concepts:
        concept_id = concept.get("id")
        if concept_id and concept_id not in used_ids:
            normalized.append(
                {
                    "concept_id": concept_id,
                    "title": concept.get("title", ""),
                    "rank": len(normalized) + 1,
                    "score": 3.0,
                    "reason": "No ranking was returned for this concept.",
                }
            )

    return normalized


def _find_concept_id_by_title(title: str, concepts: list[dict[str, Any]]) -> str | None:
    title_lower = title.lower().strip()
    for concept in concepts:
        if str(concept.get("title", "")).lower().strip() == title_lower:
            return concept.get("id")
    return None


async def _persist_rankings(
    session: AsyncSession,
    run_id: str,
    rankings: list[dict[str, Any]],
) -> None:
    ranking_by_id = {uuid.UUID(item["concept_id"]): item for item in rankings}
    result = await session.scalars(
        select(Concept).where(
            Concept.run_id == uuid.UUID(run_id),
            Concept.id.in_(ranking_by_id.keys()),
        )
    )
    for concept in result:
        metadata = dict(concept.metadata_ or {})
        metadata["ranking"] = ranking_by_id[concept.id]
        concept.metadata_ = metadata
    await session.commit()


def _apply_rankings(
    concepts: list[dict[str, Any]],
    rankings: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    ranking_by_id = {item["concept_id"]: item for item in rankings}
    ranked = []
    for concept in concepts:
        concept_copy = dict(concept)
        if ranking := ranking_by_id.get(concept.get("id")):
            concept_copy["ranking"] = ranking
        ranked.append(concept_copy)
    return sorted(
        ranked,
        key=lambda item: item.get("ranking", {}).get("rank", 999),
    )
