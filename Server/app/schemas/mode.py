from typing import Any

from app.schemas.common import APIModel


class ModeSummary(APIModel):
    key: str
    name: str
    description: str | None = None


class ModeConfig(APIModel):
    key: str
    name: str
    description: str | None = None
    auto_generated: bool = False
    required_inputs: list[str] = []
    retrieval: dict[str, Any] = {}
    research: dict[str, Any] = {}
    generation: dict[str, Any] = {}
    clarification: dict[str, Any] = {}
    refinement: dict[str, Any] = {}
    quality_criteria: list[dict[str, Any]] = []
    save: dict[str, Any] = {}
