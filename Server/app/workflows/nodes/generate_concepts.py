import json
import logging
import uuid
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Concept, WorkflowRun
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class GeneratedConcept(BaseModel):
    title: str
    angle: str = ""
    summary: str = ""
    content: str | None = None
    risks: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)


class ConceptsOutput(BaseModel):
    concepts: list[GeneratedConcept]


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "generate_concepts"
    mode_config = state["mode_config"]
    concepts_count = int(mode_config.get("generation", {}).get("concepts_count", 3))

    output = await llm_service.generate_structured(
        system_prompt=(
            "You generate distinct creative concepts for a workflow mode. "
            "Use only the provided prompt, intent, and retrieved context. Return JSON only."
        ),
        user_prompt=(
            f"You are generating concepts for mode: {mode_config.get('name', state['mode_key'])}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            f"Extracted intent:\n{json.dumps(state['extracted_intent'], ensure_ascii=False)}\n\n"
            f"Relevant context:\n{state['context_summary'] or 'No context retrieved.'}\n\n"
            f"Web research:\n{state['web_research_summary'] or 'No web research used.'}\n\n"
            f"Mode rules:\n{json.dumps(mode_config, ensure_ascii=False)}\n\n"
            f"Generate exactly {concepts_count} distinct concepts."
        ),
        output_schema=ConceptsOutput,
    )

    concepts = output.concepts[:concepts_count]
    drafts: list[dict[str, Any]] = []
    run_uuid = uuid.UUID(state["run_id"])
    for generated in concepts:
        concept = Concept(
            run_id=run_uuid,
            title=generated.title,
            angle=generated.angle,
            summary=generated.summary,
            metadata_={
                "risks": generated.risks,
                "questions": generated.questions,
                "initial_content": generated.content,
            },
        )
        session.add(concept)
        await session.flush()
        drafts.append(
            {
                "id": str(concept.id),
                "title": generated.title,
                "angle": generated.angle,
                "summary": generated.summary,
                "content": generated.content,
                "risks": generated.risks,
                "questions": generated.questions,
            }
        )

    run_model = await session.get(WorkflowRun, run_uuid)
    if run_model:
        run_model.status = "concepts_generated"

    await session.commit()
    state["concepts"] = drafts
    logger.info("generate_concepts complete run_id=%s count=%d", state["run_id"], len(drafts))
    return state
