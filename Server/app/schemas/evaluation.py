import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.schemas.common import APIModel


class EvaluationRead(APIModel):
    id: uuid.UUID
    concept_version_id: uuid.UUID
    total_score: Decimal | None
    criteria: dict[str, Any]
    critique: str | None
    suggestions: str | None
    created_at: datetime
