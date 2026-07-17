from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml
from fastapi import status

from app.core.errors import AppError

AUTO_MODE_KEY = "auto"
AUTO_MODE_SUMMARY = {
    "key": AUTO_MODE_KEY,
    "name": "Auto-generated Mode",
    "description": "Let the AI create a run-specific workflow mode from the first prompt.",
}
AUTO_MODE_CONFIG = {
    **AUTO_MODE_SUMMARY,
    "auto_generated": True,
    "required_inputs": [],
    "retrieval": {
        "folders": [],
        "tags": [],
        "max_chunks": 8,
    },
    "research": {
        "web_search_enabled": False,
        "max_results": 5,
        "search_depth": "basic",
    },
    "generation": {
        "concepts_count": 3,
        "output_format": [
            "title",
            "angle",
            "summary",
            "risks",
            "questions",
        ],
    },
    "clarification": {
        "max_questions": 3,
        "question_focus": [
            "goal",
            "audience",
            "constraints",
            "tone",
            "success criteria",
        ],
    },
    "refinement": {
        "style_rules": [
            "Fit the final format implied by the user's prompt.",
            "Keep assumptions explicit.",
            "Use concrete details when available.",
        ],
    },
    "quality_criteria": [
        {
            "key": "intent_fit",
            "description": "The output directly satisfies the user's actual request.",
        },
        {
            "key": "specificity",
            "description": "The output uses concrete, useful detail instead of generic wording.",
        },
        {
            "key": "usefulness",
            "description": "The output is actionable for the user's likely next step.",
        },
        {
            "key": "clarity",
            "description": "The output is easy to understand and well structured.",
        },
    ],
    "save": {
        "output_folder": "Generated/Auto",
        "filename_template": "{date}-{slug}.md",
    },
}


class ModeService:
    def __init__(self, modes_dir: Path | None = None) -> None:
        self.modes_dir = modes_dir or Path(__file__).resolve().parents[1] / "modes"

    def list_modes(self) -> list[dict[str, Any]]:
        modes = [self._load_yaml(path) for path in sorted(self.modes_dir.glob("*.yaml"))]
        return [deepcopy(AUTO_MODE_SUMMARY)] + [
            {
                "key": mode["key"],
                "name": mode.get("name", mode["key"]),
                "description": mode.get("description"),
            }
            for mode in modes
        ]

    def get_mode(self, mode_key: str) -> dict[str, Any]:
        self._validate_mode_key(mode_key)
        if self.is_auto_mode(mode_key):
            return deepcopy(AUTO_MODE_CONFIG)

        path = self.modes_dir / f"{mode_key}.yaml"
        if not path.exists():
            raise AppError(
                "MODE_NOT_FOUND",
                "Mode was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        mode = self._load_yaml(path)
        if mode.get("key") != mode_key:
            raise AppError("MODE_NOT_FOUND", "Mode key does not match config filename.")
        return mode

    def public_config(self, mode_key: str) -> dict[str, Any]:
        config = deepcopy(self.get_mode(mode_key))
        config.pop("prompt_templates", None)
        return config

    def is_auto_mode(self, mode_key: str) -> bool:
        return mode_key == AUTO_MODE_KEY

    def _load_yaml(self, path: Path) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as file:
            data = yaml.safe_load(file) or {}
        if not isinstance(data, dict) or "key" not in data:
            raise AppError(
                "MODE_NOT_FOUND",
                "Invalid mode config.",
                details={"path": str(path)},
            )
        return data

    def _validate_mode_key(self, mode_key: str) -> None:
        if not mode_key.replace("_", "").replace("-", "").isalnum():
            raise AppError(
                "MODE_NOT_FOUND",
                "Invalid mode key.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
