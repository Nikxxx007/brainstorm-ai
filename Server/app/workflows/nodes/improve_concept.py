import json
import logging
import uuid

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ConceptVersion, WorkflowRun
from app.db.repositories.concepts import latest_version, next_version_number
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class ImprovedOutput(BaseModel):
    content: str


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "improve_output"
    selected_concept_id = uuid.UUID(state["selected_concept_id"])
    previous = await latest_version(session, selected_concept_id)
    if previous is None:
        return state

    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        run_model.status = "needs_improvement"
        await session.commit()

    output = await llm_service.generate_structured(
        system_prompt=(
            "You improve a creative output using the evaluation critique. "
            "Preserve the selected concept and do not add unsupported facts. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(state['mode_config'], ensure_ascii=False)}\n\n"
            f"Previous output:\n{previous.content}\n\n"
            f"Evaluation:\n{json.dumps(state['evaluation'], ensure_ascii=False)}\n\n"
            "Create an improved version."
        ),
        output_schema=ImprovedOutput,
    )

    version = ConceptVersion(
        concept_id=selected_concept_id,
        version_number=await next_version_number(session, selected_concept_id),
        content=output.content,
        change_reason="Improved based on rubric evaluation.",
        metadata_={"node": "improve_concept", "previous_version_id": str(previous.id)},
    )
    session.add(version)
    await session.commit()

    state["improvement_count"] = state.get("improvement_count", 0) + 1
    state["refined_output"] = output.content
    logger.info(
        "improve_concept complete run_id=%s improvement_count=%d",
        state["run_id"],
        state["improvement_count"],
    )
    return state
