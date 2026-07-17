import json
import logging
import uuid

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowRun
from app.services.llm_service import LLMService
from app.services.web_research_service import WebResearchService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class ExternalResearchDecisionOutput(BaseModel):
    needed: bool
    query: str | None = None
    reason: str = ""


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
    web_research_service: WebResearchService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "needs_external_research"
    if not web_research_service.is_available(state["mode_config"]):
        state["external_research_needed"] = False
        state["web_research_query"] = None
        return state

    output = await llm_service.generate_structured(
        system_prompt=(
            "Decide whether this creative workflow needs external web research. "
            "Use web research only when current facts, market examples, recent data, "
            "or public references would materially improve the result. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(state['mode_config'], ensure_ascii=False)}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            f"Extracted intent:\n{json.dumps(state['extracted_intent'], ensure_ascii=False)}\n\n"
            f"Missing inputs:\n{json.dumps(state['missing_inputs'], ensure_ascii=False)}\n\n"
            f"Retrieved local context count: {len(state['retrieved_chunks'])}\n\n"
            "Return whether web research is needed, the best search query if needed, and a short reason."
        ),
        output_schema=ExternalResearchDecisionOutput,
    )

    state["external_research_needed"] = bool(output.needed and output.query)
    state["web_research_query"] = output.query if state["external_research_needed"] else None

    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        metadata = dict(run_model.metadata_ or {})
        metadata["external_research_decision"] = {
            "needed": state["external_research_needed"],
            "query": state["web_research_query"],
            "reason": output.reason,
        }
        run_model.metadata_ = metadata
        await session.commit()

    logger.info(
        "needs_external_research complete run_id=%s needed=%s",
        state["run_id"],
        state["external_research_needed"],
    )
    return state
