import uuid
from datetime import datetime

from pydantic import Field

from app.schemas.common import APIModel


class ProjectCreate(APIModel):
    name: str = Field(min_length=1)
    description: str | None = None
    goal: str | None = None


class ProjectUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1)
    description: str | None = None
    goal: str | None = None
    status: str | None = None


class ProjectRead(APIModel):
    id: uuid.UUID
    name: str
    description: str | None
    goal: str | None
    status: str
    created_at: datetime
    updated_at: datetime
