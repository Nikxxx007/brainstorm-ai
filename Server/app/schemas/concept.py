import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import Field

from app.schemas.common import APIModel
from app.schemas.evaluation import EvaluationRead


class ConceptVersionRead(APIModel):
    id: uuid.UUID
    concept_id: uuid.UUID
    version_number: int
    content: str
    change_reason: str | None
    metadata: dict[str, Any] | None = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
    )
    created_at: datetime
    evaluations: list[EvaluationRead] = []


class ConceptRead(APIModel):
    id: uuid.UUID
    run_id: uuid.UUID
    title: str
    angle: str | None
    summary: str | None
    status: str
    selected: bool
    score: Decimal | None
    metadata: dict[str, Any] | None = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
    )
    created_at: datetime
    versions: list[ConceptVersionRead] = []


class SelectConceptRequest(APIModel):
    concept_id: uuid.UUID
