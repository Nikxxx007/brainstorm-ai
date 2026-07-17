import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import AppError
from app.db.models import ModeProposal, WorkflowRun
from app.db.repositories.mode_proposals import get_mode_proposal
from app.db.repositories.projects import get_project
from app.schemas.mode_proposal import (
    ModeProposalAcceptRequest,
    ModeProposalAccepted,
    ModeProposalCreate,
    ModeProposalRead,
    ModeProposalRegenerateRequest,
    ModeProposalUpdate,
)
from app.schemas.run import RunCreated
from app.services.generated_mode_service import GeneratedModeService

router = APIRouter(prefix="/mode-proposals", tags=["mode-proposals"])


@router.post("", response_model=ModeProposalRead)
async def create_mode_proposal(
    payload: ModeProposalCreate,
    session: AsyncSession = Depends(get_session),
) -> ModeProposal:
    await get_project(session, payload.project_id)
    mode_config = await GeneratedModeService().generate_config(user_prompt=payload.input_prompt)
    proposal = ModeProposal(
        project_id=payload.project_id,
        input_prompt=payload.input_prompt,
        mode_config=mode_config,
        status="proposed",
        revision=1,
        metadata_={"source": "llm_generated"},
    )
    session.add(proposal)
    await session.commit()
    await session.refresh(proposal)
    return proposal


@router.get("/{proposal_id}", response_model=ModeProposalRead)
async def read_mode_proposal(
    proposal_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> ModeProposal:
    return await get_mode_proposal(session, proposal_id)


@router.patch("/{proposal_id}", response_model=ModeProposalRead)
async def update_mode_proposal(
    proposal_id: uuid.UUID,
    payload: ModeProposalUpdate,
    session: AsyncSession = Depends(get_session),
) -> ModeProposal:
    proposal = await get_mode_proposal(session, proposal_id)
    _ensure_editable(proposal)
    proposal.mode_config = GeneratedModeService().normalize_config(payload.mode_config)
    proposal.status = "edited"
    metadata = dict(proposal.metadata_ or {})
    metadata["source"] = "user_edited"
    proposal.metadata_ = metadata
    await session.commit()
    await session.refresh(proposal)
    return proposal


@router.post("/{proposal_id}/regenerate", response_model=ModeProposalRead)
async def regenerate_mode_proposal(
    proposal_id: uuid.UUID,
    payload: ModeProposalRegenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> ModeProposal:
    proposal = await get_mode_proposal(session, proposal_id)
    _ensure_editable(proposal)
    service = GeneratedModeService()
    proposal.mode_config = await service.generate_config(
        user_prompt=proposal.input_prompt,
        feedback=payload.feedback,
        previous_config=proposal.mode_config,
    )
    proposal.status = "proposed"
    proposal.revision += 1
    metadata = dict(proposal.metadata_ or {})
    metadata["source"] = "llm_regenerated"
    if payload.feedback:
        metadata["last_regeneration_feedback"] = payload.feedback
    proposal.metadata_ = metadata
    await session.commit()
    await session.refresh(proposal)
    return proposal


@router.post("/{proposal_id}/accept", response_model=ModeProposalAccepted)
async def accept_mode_proposal(
    proposal_id: uuid.UUID,
    payload: ModeProposalAcceptRequest,
    session: AsyncSession = Depends(get_session),
) -> ModeProposalAccepted:
    proposal = await get_mode_proposal(session, proposal_id)
    _ensure_editable(proposal)

    if payload.mode_config is not None:
        proposal.mode_config = GeneratedModeService().normalize_config(payload.mode_config)
        proposal.revision += 1

    run = WorkflowRun(
        project_id=proposal.project_id,
        mode_proposal_id=proposal.id,
        mode_key="auto",
        input_prompt=proposal.input_prompt,
        metadata_={
            "mode_proposal_id": str(proposal.id),
            "generated_mode_config": proposal.mode_config,
        },
    )
    session.add(run)
    await session.flush()

    proposal.status = "accepted"
    metadata = dict(proposal.metadata_ or {})
    metadata["accepted_run_id"] = str(run.id)
    proposal.metadata_ = metadata

    await session.commit()
    await session.refresh(proposal)
    await session.refresh(run)
    return ModeProposalAccepted(
        proposal=ModeProposalRead.model_validate(proposal),
        run=RunCreated(run_id=run.id, status=run.status, mode_proposal_id=proposal.id),
    )


def _ensure_editable(proposal: ModeProposal) -> None:
    if proposal.status == "accepted":
        raise AppError(
            "MODE_PROPOSAL_LOCKED",
            "Accepted mode proposals cannot be edited or regenerated.",
            status_code=status.HTTP_409_CONFLICT,
        )
