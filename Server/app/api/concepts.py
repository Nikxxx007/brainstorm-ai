import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.db.models import Concept
from app.db.repositories.concepts import get_concept
from app.schemas.concept import ConceptRead

router = APIRouter(prefix="/concepts", tags=["concepts"])


@router.get("/{concept_id}", response_model=ConceptRead)
async def read_concept(concept_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> Concept:
    return await get_concept(session, concept_id)
