import json
import logging
import uuid

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Question, WorkflowRun
from app.services.llm_service import LLMService
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)


class GeneratedQuestion(BaseModel):
    question_text: str
    reason: str = ""


class QuestionsOutput(BaseModel):
    questions: list[GeneratedQuestion] = Field(default_factory=list)


async def run(
    state: CreativeWorkflowState,
    session: AsyncSession,
    llm_service: LLMService,
) -> CreativeWorkflowState:
    state["workflow_phase"] = "generate_questions"
    mode_config = state["mode_config"]
    max_questions = int(mode_config.get("clarification", {}).get("max_questions", 3))

    output = await llm_service.generate_structured(
        system_prompt=(
            "You ask clarification questions that improve the generated creative concepts. "
            "Ask only questions that materially change the final output. Return JSON only."
        ),
        user_prompt=(
            f"Mode config:\n{json.dumps(mode_config, ensure_ascii=False)}\n\n"
            f"User prompt:\n{state['user_prompt']}\n\n"
            f"Concepts:\n{json.dumps(state['concepts'], ensure_ascii=False)}\n\n"
            f"Missing inputs:\n{state['missing_inputs']}\n\n"
            f"Question focus:\n{mode_config.get('clarification', {}).get('question_focus', [])}\n\n"
            f"Generate at most {max_questions} questions."
        ),
        output_schema=QuestionsOutput,
    )

    run_uuid = uuid.UUID(state["run_id"])
    saved_questions = []
    for generated in output.questions[:max_questions]:
        question = Question(
            run_id=run_uuid,
            question_text=generated.question_text,
            reason=generated.reason,
        )
        session.add(question)
        await session.flush()
        saved_questions.append(
            {
                "id": str(question.id),
                "question_text": question.question_text,
                "reason": question.reason or "",
            }
        )

    run_model = await session.get(WorkflowRun, run_uuid)
    if run_model:
        run_model.status = "waiting_for_user_answers"

    await session.commit()
    state["questions"] = saved_questions
    logger.info("generate_questions complete run_id=%s count=%d", state["run_id"], len(saved_questions))
    return state
