import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowRun
from app.services.retrieval_service import RetrievalService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    retrieval_service: RetrievalService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "retrieve_knowledge"
    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        run_model.status = "retrieving_context"
        await session.commit()

    package = await retrieval_service.retrieve_context(
        query=state["user_prompt"],
        mode_key=state["mode_key"],
        project_id=state["project_id"],
        limit=state["mode_config"].get("retrieval", {}).get(
            "max_chunks",
            8,
        ),
        mode_config=state["mode_config"],
    )

    state["retrieved_chunks"] = package.chunks
    state["context_summary"] = package.summary

    if run_model:
        run_model.retrieved_context = {"chunks": package.chunks, "summary": package.summary}
        await session.commit()

    logger.info(
        "retrieve_context complete run_id=%s count=%d",
        state["run_id"],
        len(package.chunks),
    )
    return state
