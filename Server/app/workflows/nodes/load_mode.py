import logging
import uuid

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import WorkflowRun
from app.services.llm_service import LLMService
from app.services.mode_service import ModeService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    mode_service: ModeService,
    _llm_service: LLMService,
) -> CreativeWorkflowState:
    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if mode_service.is_auto_mode(state["mode_key"]):
        mode_config = _accepted_auto_mode_config(run_model)
    else:
        mode_config = mode_service.get_mode(state["mode_key"])

    state["mode_config"] = mode_config
    state["workflow_phase"] = "load_mode"

    if run_model:
        metadata = dict(run_model.metadata_ or {})
        metadata["mode"] = {
            "key": mode_config.get("key", state["mode_key"]),
            "name": mode_config.get("name"),
            "auto_generated": bool(mode_config.get("auto_generated")),
        }
        if mode_config.get("auto_generated"):
            metadata["generated_mode_config"] = mode_config
        run_model.metadata_ = metadata
        await session.commit()

    logger.info(
        "load_mode complete run_id=%s mode_key=%s",
        state["run_id"],
        state["mode_key"],
    )
    return state


def _accepted_auto_mode_config(run_model: WorkflowRun | None) -> dict:
    metadata = dict(run_model.metadata_ or {}) if run_model else {}
    mode_config = metadata.get("generated_mode_config")
    if isinstance(mode_config, dict):
        return mode_config

    raise AppError(
        "AUTO_MODE_PROPOSAL_REQUIRED",
        "Auto mode runs must be created from an accepted mode proposal.",
        status_code=status.HTTP_409_CONFLICT,
    )
