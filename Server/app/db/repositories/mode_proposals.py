import uuid

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import ModeProposal


async def get_mode_proposal(session: AsyncSession, proposal_id: uuid.UUID) -> ModeProposal:
    proposal = await session.get(ModeProposal, proposal_id)
    if proposal is None:
        raise AppError(
            "MODE_PROPOSAL_NOT_FOUND",
            "Mode proposal was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return proposal
