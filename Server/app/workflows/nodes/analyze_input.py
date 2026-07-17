import json
import logging
import uuid

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowRun
from app.services.llm_service import LLMService
from app.services.mode_service import ModeService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class AnalyzeInputOutput(BaseModel):
    extracted_intent: dict = Field(default_factory=dict)
    missing_inputs: list[str] = Field(default_factory=list)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    mode_service: ModeService,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "analyze_input"
    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    mode_config = state.get("mode_config") or mode_service.get_mode(state["mode_key"])
    required_inputs = mode_config.get("required_inputs", [])

    if run_model:
        run_model.status = "analyzing_input"
        await session.commit()

    output = await llm_service.generate_structured(
        system_prompt=(
            "You extract structured intent for a deterministic creative workflow. "
            "Do not invent facts. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(mode_config, ensure_ascii=False)}\n\n"
            f"Required inputs: {required_inputs}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            "Extract the user intent and list required inputs that are missing or unclear."
        ),
        output_schema=AnalyzeInputOutput,
    )

    missing_inputs = list(dict.fromkeys(output.missing_inputs + _heuristic_missing(required_inputs, state["user_prompt"])))
    extracted_intent = dict(output.extracted_intent)
    extracted_intent.setdefault("raw_prompt", state["user_prompt"])

    state["mode_config"] = mode_config
    state["extracted_intent"] = extracted_intent
    state["missing_inputs"] = missing_inputs

    if run_model:
        run_model.extracted_intent = {
            "intent": extracted_intent,
            "missing_inputs": missing_inputs,
        }
        await session.commit()

    logger.info("analyze_input complete run_id=%s missing=%s", state["run_id"], missing_inputs)
    return state


def _heuristic_missing(required_inputs: list[str], prompt: str) -> list[str]:
    prompt_lower = prompt.lower()
    missing = []
    for required in required_inputs:
        readable = required.replace("_", " ")
        if readable not in prompt_lower and required not in prompt_lower:
            missing.append(required)
    return missing
