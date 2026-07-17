import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIModel
from app.schemas.run import RunCreated


class ModeProposalCreate(APIModel):
    project_id: uuid.UUID
    input_prompt: str = Field(min_length=1)


class ModeProposalUpdate(APIModel):
    mode_config: dict[str, Any]


class ModeProposalRegenerateRequest(APIModel):
    feedback: str | None = None


class ModeProposalAcceptRequest(APIModel):
    mode_config: dict[str, Any] | None = None


class ModeProposalRead(APIModel):
    id: uuid.UUID
    project_id: uuid.UUID
    input_prompt: str
    status: str
    revision: int
    mode_config: dict[str, Any]
    metadata: dict[str, Any] | None = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
    )
    created_at: datetime
    updated_at: datetime


class ModeProposalAccepted(APIModel):
    proposal: ModeProposalRead
    run: RunCreated
