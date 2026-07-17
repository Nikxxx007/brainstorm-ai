import json
import logging
import uuid
from decimal import Decimal

from fastapi import status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import ConceptVersion, Evaluation, WorkflowRun
from app.db.repositories.concepts import latest_version
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class EvaluationOutput(BaseModel):
    total_score: float = Field(ge=0, le=5)
    criteria: dict[str, dict]
    critique: str = ""
    suggestions: str = ""


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "evaluate_output"
    if not state.get("selected_concept_id"):
        raise AppError("INVALID_WORKFLOW_STATE", "No selected concept is available.")

    version = await latest_version(session, uuid.UUID(state["selected_concept_id"]))
    if not version:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "No concept version is available to evaluate.",
            status_code=status.HTTP_409_CONFLICT,
        )

    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        run_model.status = "evaluating"
        await session.commit()

    output = await llm_service.generate_structured(
        system_prompt=(
            "You evaluate creative output against the supplied rubric. "
            "Score each criterion from 1 to 5 and return JSON only."
        ),
        user_prompt=(
            f"Mode quality criteria:\n{json.dumps(state['mode_config'].get('quality_criteria', []), ensure_ascii=False)}\n\n"
            f"Output to evaluate:\n{version.content}\n\n"
            "Return total_score as an average from 1 to 5, plus criterion reasons, critique, and suggestions."
        ),
        output_schema=EvaluationOutput,
    )

    evaluation = Evaluation(
        concept_version_id=version.id,
        total_score=Decimal(str(output.total_score)),
        criteria=output.criteria,
        critique=output.critique,
        suggestions=output.suggestions,
    )
    session.add(evaluation)
    await session.commit()

    state["evaluation"] = {
        "total_score": output.total_score,
        "criteria": output.criteria,
        "critique": output.critique,
        "suggestions": output.suggestions,
    }
    logger.info("evaluate_concept complete run_id=%s score=%.2f", state["run_id"], output.total_score)
    return state
