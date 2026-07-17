import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import AppError
from app.db.models import Concept, ConceptVersion, Question, WorkflowRun


async def get_run(session: AsyncSession, run_id: uuid.UUID) -> WorkflowRun:
    if isinstance(run_id, str):
        run_id = uuid.UUID(run_id)
    run = await session.get(WorkflowRun, run_id)
    if not run:
        raise AppError("RUN_NOT_FOUND", "Workflow run was not found.", status_code=status.HTTP_404_NOT_FOUND)
    return run


async def get_run_detail(session: AsyncSession, run_id: uuid.UUID) -> WorkflowRun:
    if isinstance(run_id, str):
        run_id = uuid.UUID(run_id)
    result = await session.scalars(
        select(WorkflowRun)
        .where(WorkflowRun.id == run_id)
        .options(
            selectinload(WorkflowRun.concepts)
            .selectinload(Concept.versions)
            .selectinload(ConceptVersion.evaluations),
            selectinload(WorkflowRun.questions).selectinload(Question.answers),
        )
    )
    run = result.first()
    if not run:
        raise AppError("RUN_NOT_FOUND", "Workflow run was not found.", status_code=status.HTTP_404_NOT_FOUND)
    return run
