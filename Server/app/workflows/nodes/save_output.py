import logging
import uuid

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import Concept, WorkflowRun
from app.db.repositories.concepts import latest_evaluation, latest_version
from app.services.markdown_export_service import MarkdownExportService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    markdown_export_service: MarkdownExportService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "save_markdown"
    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    concept = (
        await session.get(Concept, uuid.UUID(state["selected_concept_id"]))
        if state.get("selected_concept_id")
        else None
    )
    if not run_model or not concept:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "Run and selected concept are required before saving.",
            status_code=status.HTTP_409_CONFLICT,
        )

    version = await latest_version(session, concept.id)
    if not version:
        raise AppError("INVALID_WORKFLOW_STATE", "No concept version is available to save.")
    evaluation = await latest_evaluation(session, version.id)

    exported_path = markdown_export_service.export_run_output(
        run=run_model,
        concept=concept,
        version=version,
        evaluation=evaluation,
        mode_config=state["mode_config"],
    )

    run_model.final_output = version.content
    run_model.status = "finalized"
    metadata = dict(run_model.metadata_ or {})
    metadata["exported_markdown_path"] = exported_path
    metadata["selected_concept_id"] = str(concept.id)
    metadata["final_version_id"] = str(version.id)
    run_model.metadata_ = metadata
    concept.status = "final"
    if evaluation and evaluation.total_score is not None:
        concept.score = evaluation.total_score

    await session.commit()

    state["final_output"] = version.content
    state["exported_markdown_path"] = exported_path
    logger.info("save_output complete run_id=%s path=%s", state["run_id"], exported_path)
    return state
