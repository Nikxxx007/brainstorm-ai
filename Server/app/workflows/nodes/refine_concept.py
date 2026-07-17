import json
import logging
import uuid

from fastapi import status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import Concept, ConceptVersion, WorkflowRun
from app.db.repositories.concepts import next_version_number
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class RefinedOutput(BaseModel):
    content: str


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "refine_selected_concept"
    concept = await _selected_concept(session, state["run_id"], state.get("selected_concept_id"))

    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        run_model.status = "refining"
        await session.commit()

    output = await llm_service.generate_structured(
        system_prompt=(
            "You refine the selected concept into the mode's final output format. "
            "Use user answers and retrieved context, but do not invent unavailable facts. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(state['mode_config'], ensure_ascii=False)}\n\n"
            f"Selected concept:\n{json.dumps(_concept_payload(concept), ensure_ascii=False)}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            f"User answers:\n{json.dumps(state['user_answers'], ensure_ascii=False)}\n\n"
            f"Retrieved context:\n{state['context_summary'] or 'No context retrieved.'}\n\n"
            f"Web research:\n{state['web_research_summary'] or 'No web research used.'}\n\n"
            "Create the refined final output for this mode."
        ),
        output_schema=RefinedOutput,
    )

    version = ConceptVersion(
        concept_id=concept.id,
        version_number=await next_version_number(session, concept.id),
        content=output.content,
        change_reason="Initial refinement from selected concept and user answers.",
        metadata_={"node": "refine_concept"},
    )
    session.add(version)
    concept.status = "approved"
    await session.commit()

    state["selected_concept_id"] = str(concept.id)
    state["refined_output"] = output.content
    logger.info("refine_concept complete run_id=%s concept_id=%s", state["run_id"], concept.id)
    return state


async def _selected_concept(
    session: AsyncSession,
    run_id: str,
    selected_concept_id: str | None,
) -> Concept:
    stmt = select(Concept).where(Concept.run_id == uuid.UUID(run_id))
    if selected_concept_id:
        stmt = stmt.where(Concept.id == uuid.UUID(selected_concept_id))
    else:
        stmt = stmt.where(Concept.selected.is_(True))
    result = await session.scalars(stmt.limit(1))
    concept = result.first()
    if not concept:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "A concept must be selected before refinement.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return concept


def _concept_payload(concept: Concept) -> dict:
    return {
        "id": str(concept.id),
        "title": concept.title,
        "angle": concept.angle,
        "summary": concept.summary,
        "metadata": concept.metadata_ or {},
    }
