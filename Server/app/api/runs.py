import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import AppError
from app.db.models import Answer, Concept, Evaluation, Question, WorkflowRun
from app.db.repositories.concepts import get_concept
from app.db.repositories.mode_proposals import get_mode_proposal
from app.db.repositories.projects import get_project
from app.db.repositories.runs import get_run, get_run_detail
from app.schemas.concept import ConceptRead, SelectConceptRequest
from app.schemas.evaluation import EvaluationRead
from app.schemas.run import (
    RunCreate,
    RunCreated,
    RunPromptUpdate,
    RunRead,
    RunStartResponse,
    SubmitAnswersRequest,
)
from app.services.concept_service import ConceptService
from app.services.mode_service import ModeService
from app.workflows.creative_workflow import CreativeWorkflowEngine

router = APIRouter(prefix="/runs", tags=["runs"])
PROMPT_EDITABLE_STATUSES = {
    "created",
    "failed",
    "concepts_generated",
    "waiting_for_user_answers",
}


@router.post("", response_model=RunCreated)
async def create_run(
    payload: RunCreate,
    session: AsyncSession = Depends(get_session),
) -> RunCreated:
    await get_project(session, payload.project_id)
    mode_service = ModeService()
    mode_service.get_mode(payload.mode_key)
    metadata = {}
    mode_proposal_id = None

    if mode_service.is_auto_mode(payload.mode_key):
        if payload.mode_proposal_id is None:
            raise AppError(
                "AUTO_MODE_PROPOSAL_REQUIRED",
                "Create or accept a mode proposal before creating an auto-mode run.",
                status_code=status.HTTP_409_CONFLICT,
            )
        proposal = await get_mode_proposal(session, payload.mode_proposal_id)
        if proposal.project_id != payload.project_id:
            raise AppError(
                "INVALID_MODE_PROPOSAL",
                "Mode proposal does not belong to this project.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if proposal.status == "accepted":
            raise AppError(
                "MODE_PROPOSAL_LOCKED",
                "Accepted mode proposals cannot be used to create another run.",
                status_code=status.HTTP_409_CONFLICT,
            )
        if proposal.input_prompt != payload.input_prompt:
            raise AppError(
                "INVALID_MODE_PROPOSAL",
                "Mode proposal input prompt must match the run input prompt.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        metadata = {
            "mode_proposal_id": str(proposal.id),
            "generated_mode_config": proposal.mode_config,
        }
        mode_proposal_id = proposal.id
        proposal.status = "accepted"
    elif payload.mode_proposal_id is not None:
        raise AppError(
            "INVALID_MODE_PROPOSAL",
            "Mode proposals can only be used with auto mode.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    run = WorkflowRun(
        project_id=payload.project_id,
        mode_proposal_id=mode_proposal_id,
        mode_key=payload.mode_key,
        input_prompt=payload.input_prompt,
        metadata_=metadata or None,
    )
    session.add(run)
    await session.flush()
    if mode_proposal_id is not None:
        proposal_metadata = dict(proposal.metadata_ or {})
        proposal_metadata["accepted_run_id"] = str(run.id)
        proposal.metadata_ = proposal_metadata
    await session.commit()
    await session.refresh(run)
    return RunCreated(
        run_id=run.id,
        status=run.status,
        mode_proposal_id=run.mode_proposal_id,
    )


@router.post("/{run_id}/start", response_model=RunStartResponse)
async def start_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> RunStartResponse:
    run = await get_run(session, run_id)
    if run.status not in {"created", "failed"}:
        detail = await get_run_detail(session, run_id)
        return RunStartResponse(
            run_id=detail.id,
            status=detail.status,
            concepts=detail.concepts,
            questions=detail.questions,
            retrieved_context=detail.retrieved_context,
        )

    await CreativeWorkflowEngine(session).start_until_wait(str(run_id))
    detail = await get_run_detail(session, run_id)
    return RunStartResponse(
        run_id=detail.id,
        status=detail.status,
        concepts=detail.concepts,
        questions=detail.questions,
        retrieved_context=detail.retrieved_context,
    )


@router.get("/{run_id}", response_model=RunRead)
async def read_run(run_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> RunRead:
    run = await get_run_detail(session, run_id)
    return _run_read(run)


@router.patch("/{run_id}/prompt", response_model=RunRead)
async def update_run_prompt(
    run_id: uuid.UUID,
    payload: RunPromptUpdate,
    session: AsyncSession = Depends(get_session),
) -> RunRead:
    run = await get_run(session, run_id)
    if run.status not in PROMPT_EDITABLE_STATUSES:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "Run prompt can only be edited before finalization while the workflow is paused.",
            status_code=status.HTTP_409_CONFLICT,
            details={
                "status": run.status,
                "editable_statuses": sorted(PROMPT_EDITABLE_STATUSES),
            },
        )

    if run.input_prompt != payload.input_prompt:
        await _reset_run_after_prompt_edit(session, run, payload.input_prompt)

    detail = await get_run_detail(session, run_id)
    return _run_read(detail)


@router.post("/{run_id}/select-concept", response_model=ConceptRead)
async def select_run_concept(
    run_id: uuid.UUID,
    payload: SelectConceptRequest,
    session: AsyncSession = Depends(get_session),
) -> Concept:
    await get_run(session, run_id)
    await ConceptService(session).select_for_run(run_id, payload.concept_id)
    return await get_concept(session, payload.concept_id)


@router.post("/{run_id}/answers", response_model=RunRead)
async def submit_answers(
    run_id: uuid.UUID,
    payload: SubmitAnswersRequest,
    session: AsyncSession = Depends(get_session),
) -> RunRead:
    run = await get_run(session, run_id)
    if run.status not in {"waiting_for_user_answers", "concepts_generated"}:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "Answers can only be submitted after questions have been generated.",
            status_code=status.HTTP_409_CONFLICT,
            details={"status": run.status},
        )
    await _ensure_concept_selected(session, run_id)

    await _persist_answers(session, run_id, payload)
    await CreativeWorkflowEngine(session).resume_to_finish(str(run_id))

    detail = await get_run_detail(session, run_id)
    return _run_read(detail)


@router.post("/{run_id}/evaluate", response_model=EvaluationRead)
async def evaluate_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> Evaluation:
    detail = await get_run_detail(session, run_id)
    evaluation = _latest_evaluation(detail)
    if not evaluation:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "No evaluation exists for this run yet.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return evaluation


async def _reset_run_after_prompt_edit(
    session: AsyncSession,
    run: WorkflowRun,
    input_prompt: str,
) -> None:
    previous_prompt = run.input_prompt

    await session.execute(delete(Question).where(Question.run_id == run.id))
    await session.execute(delete(Concept).where(Concept.run_id == run.id))

    metadata = dict(run.metadata_ or {})
    prompt_revision = int(metadata.get("prompt_revision") or 0) + 1
    metadata["prompt_revision"] = prompt_revision
    metadata["last_prompt_edit"] = {
        "edited_at": datetime.now(timezone.utc).isoformat(),
        "previous_prompt": previous_prompt,
        "new_prompt": input_prompt,
    }
    for key in (
        "langgraph",
        "selected_concept_id",
        "final_version_id",
        "exported_markdown_path",
        "external_research_decision",
        "web_research",
        "errors",
    ):
        metadata.pop(key, None)

    run.input_prompt = input_prompt
    run.status = "created"
    run.extracted_intent = None
    run.retrieved_context = None
    run.final_output = None
    run.metadata_ = metadata or None
    await session.commit()


async def _persist_answers(
    session: AsyncSession,
    run_id: uuid.UUID,
    payload: SubmitAnswersRequest,
) -> None:
    question_ids = [answer.question_id for answer in payload.answers]
    if not question_ids:
        raise AppError("INVALID_WORKFLOW_STATE", "At least one answer is required.")

    result = await session.scalars(
        select(Question).where(Question.run_id == run_id, Question.id.in_(question_ids))
    )
    questions = {question.id: question for question in result}
    missing = [str(question_id) for question_id in question_ids if question_id not in questions]
    if missing:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "One or more questions do not belong to this run.",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"question_ids": missing},
        )

    for submitted in payload.answers:
        question = questions[submitted.question_id]
        question.status = "answered"
        session.add(Answer(question_id=question.id, answer_text=submitted.answer_text))

    await session.commit()


async def _ensure_concept_selected(session: AsyncSession, run_id: uuid.UUID) -> None:
    selected = await session.scalar(
        select(Concept.id).where(Concept.run_id == run_id, Concept.selected.is_(True)).limit(1)
    )
    if not selected:
        raise AppError(
            "INVALID_WORKFLOW_STATE",
            "Select a concept before submitting answers.",
            status_code=status.HTTP_409_CONFLICT,
        )


def _run_read(run: WorkflowRun) -> RunRead:
    answers = [answer for question in run.questions for answer in question.answers]
    evaluations = [
        evaluation
        for concept in run.concepts
        for version in concept.versions
        for evaluation in version.evaluations
    ]
    base = RunRead.model_validate(run)
    return base.model_copy(update={"answers": answers, "evaluations": evaluations})


def _latest_evaluation(run: WorkflowRun) -> Evaluation | None:
    evaluations = [
        evaluation
        for concept in run.concepts
        for version in concept.versions
        for evaluation in version.evaluations
    ]
    if not evaluations:
        return None
    return sorted(evaluations, key=lambda item: item.created_at, reverse=True)[0]
