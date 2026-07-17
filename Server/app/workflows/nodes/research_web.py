import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowRun
from app.services.web_research_service import WebResearchService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    web_research_service: WebResearchService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "research_web"
    query = state.get("web_research_query") or state["user_prompt"]
    package = await web_research_service.search(
        query=query,
        mode_config=state["mode_config"],
        limit=state["mode_config"].get("research", {}).get("max_results"),
    )

    state["web_research_query"] = package.query
    state["web_research_results"] = package.results
    state["web_research_summary"] = package.summary

    run_model = await session.get(WorkflowRun, uuid.UUID(state["run_id"]))
    if run_model:
        metadata = dict(run_model.metadata_ or {})
        metadata["web_research"] = {
            "query": package.query,
            "results": package.results,
            "summary": package.summary,
        }
        run_model.metadata_ = metadata
        await session.commit()

    logger.info(
        "research_web complete run_id=%s count=%d",
        state["run_id"],
        len(package.results),
    )
    return state
