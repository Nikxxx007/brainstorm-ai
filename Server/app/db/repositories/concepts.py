import uuid

from fastapi import status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import AppError
from app.db.models import Concept, ConceptVersion, Evaluation


async def get_concept(session: AsyncSession, concept_id: uuid.UUID) -> Concept:
    if isinstance(concept_id, str):
        concept_id = uuid.UUID(concept_id)
    result = await session.scalars(
        select(Concept)
        .where(Concept.id == concept_id)
        .options(selectinload(Concept.versions).selectinload(ConceptVersion.evaluations))
    )
    concept = result.first()
    if not concept:
        raise AppError("CONCEPT_NOT_FOUND", "Concept was not found.", status_code=status.HTTP_404_NOT_FOUND)
    return concept


async def list_run_concepts(session: AsyncSession, run_id: uuid.UUID) -> list[Concept]:
    if isinstance(run_id, str):
        run_id = uuid.UUID(run_id)
    result = await session.scalars(
        select(Concept)
        .where(Concept.run_id == run_id)
        .options(selectinload(Concept.versions).selectinload(ConceptVersion.evaluations))
        .order_by(Concept.created_at)
    )
    return list(result)


async def select_concept(session: AsyncSession, run_id: uuid.UUID, concept_id: uuid.UUID) -> Concept:
    if isinstance(run_id, str):
        run_id = uuid.UUID(run_id)
    if isinstance(concept_id, str):
        concept_id = uuid.UUID(concept_id)
    concept = await session.get(Concept, concept_id)
    if not concept or concept.run_id != run_id:
        raise AppError("CONCEPT_NOT_FOUND", "Concept was not found.", status_code=status.HTTP_404_NOT_FOUND)

    await session.execute(
        update(Concept)
        .where(Concept.run_id == run_id)
        .values(selected=False, status="rejected")
    )
    concept.selected = True
    concept.status = "selected"
    await session.flush()
    return concept


async def next_version_number(session: AsyncSession, concept_id: uuid.UUID) -> int:
    if isinstance(concept_id, str):
        concept_id = uuid.UUID(concept_id)
    result = await session.scalar(
        select(func.max(ConceptVersion.version_number)).where(ConceptVersion.concept_id == concept_id)
    )
    return int(result or 0) + 1


async def latest_version(session: AsyncSession, concept_id: uuid.UUID) -> ConceptVersion | None:
    if isinstance(concept_id, str):
        concept_id = uuid.UUID(concept_id)
    result = await session.scalars(
        select(ConceptVersion)
        .where(ConceptVersion.concept_id == concept_id)
        .order_by(ConceptVersion.version_number.desc())
        .limit(1)
    )
    return result.first()


async def latest_evaluation(session: AsyncSession, concept_version_id: uuid.UUID) -> Evaluation | None:
    if isinstance(concept_version_id, str):
        concept_version_id = uuid.UUID(concept_version_id)
    result = await session.scalars(
        select(Evaluation)
        .where(Evaluation.concept_version_id == concept_version_id)
        .order_by(Evaluation.created_at.desc())
        .limit(1)
    )
    return result.first()
