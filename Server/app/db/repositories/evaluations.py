import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Concept, ConceptVersion, Evaluation


async def list_run_evaluations(session: AsyncSession, run_id: uuid.UUID) -> list[Evaluation]:
    result = await session.scalars(
        select(Evaluation)
        .join(ConceptVersion, Evaluation.concept_version_id == ConceptVersion.id)
        .join(Concept, ConceptVersion.concept_id == Concept.id)
        .where(Concept.run_id == run_id)
        .order_by(Evaluation.created_at.desc())
    )
    return list(result)
