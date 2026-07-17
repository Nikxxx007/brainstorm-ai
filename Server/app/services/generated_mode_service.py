from typing import Any

from pydantic import BaseModel, Field

from app.core.security import safe_slug
from app.services.llm_service import LLMService
from app.services.mode_service import ModeService


class GeneratedModeOutput(BaseModel):
    name: str = Field(min_length=1)
    description: str = ""
    required_inputs: list[str] = Field(default_factory=list)
    retrieval: dict[str, Any] = Field(default_factory=dict)
    research: dict[str, Any] = Field(default_factory=dict)
    generation: dict[str, Any] = Field(default_factory=dict)
    clarification: dict[str, Any] = Field(default_factory=dict)
    refinement: dict[str, Any] = Field(default_factory=dict)
    quality_criteria: list[Any] = Field(default_factory=list)
    save: dict[str, Any] = Field(default_factory=dict)


class GeneratedModeService:
    def __init__(
        self,
        mode_service: ModeService | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        self.mode_service = mode_service or ModeService()
        self.llm_service = llm_service or LLMService()

    async def generate_config(
        self,
        *,
        user_prompt: str,
        feedback: str | None = None,
        previous_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        base_config = self.mode_service.get_mode("auto")
        previous_section = (
            f"Previous proposal:\n{previous_config}\n\n"
            if previous_config
            else ""
        )
        feedback_section = f"Regeneration feedback:\n{feedback}\n\n" if feedback else ""

        output = await self.llm_service.generate_structured(
            system_prompt=(
                "You design run-specific workflow modes for an AI creative workbench. "
                "Create the mode configuration only; do not complete the user's creative task. "
                "The config must be practical, narrow, and suitable for the normal workflow stages: "
                "analyze input, retrieve knowledge, optional web research, generate concepts, "
                "rank concepts, ask questions, refine output, evaluate, and save markdown. "
                "Return JSON only."
            ),
            user_prompt=(
                f"Base auto mode defaults:\n{base_config}\n\n"
                f"User's first run input:\n{user_prompt}\n\n"
                f"{previous_section}"
                f"{feedback_section}"
                "Generate a mode config with these fields: name, description, "
                "required_inputs, retrieval, research, generation, clarification, "
                "refinement, quality_criteria, save.\n\n"
                "Rules:\n"
                "- required_inputs should be short snake_case field names.\n"
                "- retrieval should include folders, tags, and max_chunks.\n"
                "- research.web_search_enabled should be true only if fresh public facts, "
                "examples, market data, or recent references would materially improve this run.\n"
                "- generation.concepts_count should normally be 3.\n"
                "- clarification.max_questions should be 2 to 5.\n"
                "- quality_criteria should contain 4 to 7 criteria objects with key and description.\n"
                "- save.output_folder should start with Generated/Auto.\n"
            ),
            output_schema=GeneratedModeOutput,
        )
        return self.normalize_output(output)

    def normalize_config(self, mode_config: dict[str, Any]) -> dict[str, Any]:
        output = GeneratedModeOutput.model_validate(mode_config)
        return self.normalize_output(output)

    def normalize_output(self, output: GeneratedModeOutput) -> dict[str, Any]:
        return normalize_generated_mode(output, self.mode_service.get_mode("auto"))


def normalize_generated_mode(
    output: GeneratedModeOutput,
    base_config: dict[str, Any],
) -> dict[str, Any]:
    name = output.name.strip() or base_config["name"]
    mode_key = f"auto-{safe_slug(name, fallback='mode')}"

    retrieval = _dict_with_defaults(
        output.retrieval,
        base_config["retrieval"],
    )
    retrieval["folders"] = _string_list(retrieval.get("folders"))
    retrieval["tags"] = _string_list(retrieval.get("tags"))
    retrieval["max_chunks"] = _clamp_int(
        retrieval.get("max_chunks"),
        default=8,
        minimum=1,
        maximum=20,
    )

    research = _dict_with_defaults(output.research, base_config["research"])
    research["web_search_enabled"] = bool(research.get("web_search_enabled", False))
    research["max_results"] = _clamp_int(
        research.get("max_results"),
        default=5,
        minimum=1,
        maximum=10,
    )
    if research.get("search_depth") not in {"basic", "advanced"}:
        research["search_depth"] = "basic"

    generation = _dict_with_defaults(output.generation, base_config["generation"])
    generation["concepts_count"] = _clamp_int(
        generation.get("concepts_count"),
        default=3,
        minimum=1,
        maximum=5,
    )
    generation["output_format"] = _string_list(
        generation.get("output_format"),
        fallback=base_config["generation"]["output_format"],
    )

    clarification = _dict_with_defaults(output.clarification, base_config["clarification"])
    clarification["max_questions"] = _clamp_int(
        clarification.get("max_questions"),
        default=3,
        minimum=0,
        maximum=5,
    )
    clarification["question_focus"] = _string_list(
        clarification.get("question_focus"),
        fallback=base_config["clarification"]["question_focus"],
    )

    refinement = _dict_with_defaults(output.refinement, base_config["refinement"])
    refinement["style_rules"] = _string_list(
        refinement.get("style_rules"),
        fallback=base_config["refinement"]["style_rules"],
    )

    quality_criteria = []
    for index, item in enumerate(output.quality_criteria[:7], start=1):
        if isinstance(item, dict):
            key = str(item.get("key") or "")
            description = str(item.get("description") or "").strip()
        else:
            key = str(item)
            description = str(item).strip()

        if not description:
            continue

        quality_criteria.append(
            {
                "key": safe_slug(key, fallback=f"criterion_{index}").replace("-", "_"),
                "description": description,
            }
        )
    if len(quality_criteria) < 3:
        quality_criteria = base_config["quality_criteria"]

    save = _dict_with_defaults(output.save, base_config["save"])
    output_folder = str(save.get("output_folder") or "Generated/Auto").strip().strip("/")
    if not output_folder.startswith("Generated/Auto"):
        output_folder = f"Generated/Auto/{safe_slug(output_folder, fallback='custom')}"
    save["output_folder"] = output_folder
    save["filename_template"] = str(save.get("filename_template") or "{date}-{slug}.md")

    return {
        "key": mode_key,
        "name": name,
        "description": output.description.strip() or base_config["description"],
        "auto_generated": True,
        "required_inputs": [
            safe_slug(item, fallback="input").replace("-", "_")
            for item in _string_list(output.required_inputs)
        ],
        "retrieval": retrieval,
        "research": research,
        "generation": generation,
        "clarification": clarification,
        "refinement": refinement,
        "quality_criteria": quality_criteria,
        "save": save,
    }


def _dict_with_defaults(value: dict[str, Any], defaults: dict[str, Any]) -> dict[str, Any]:
    merged = dict(defaults)
    merged.update(value or {})
    return merged


def _string_list(value: Any, fallback: list[str] | None = None) -> list[str]:
    if not isinstance(value, list):
        return list(fallback or [])
    strings = [str(item).strip() for item in value if str(item).strip()]
    return strings or list(fallback or [])


def _clamp_int(value: Any, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))
