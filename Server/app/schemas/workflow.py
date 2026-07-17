from typing import Any

from app.schemas.common import APIModel


class WorkflowStatus(APIModel):
    run_id: str
    status: str
    details: dict[str, Any] = {}
