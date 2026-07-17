from app.services.mode_service import AUTO_MODE_KEY, ModeService
from app.services.generated_mode_service import GeneratedModeOutput, normalize_generated_mode


def test_auto_mode_is_virtual_and_listed() -> None:
    service = ModeService()

    modes = service.list_modes()
    auto_mode = service.get_mode(AUTO_MODE_KEY)

    assert modes[0]["key"] == AUTO_MODE_KEY
    assert auto_mode["auto_generated"] is True
    assert auto_mode["save"]["output_folder"] == "Generated/Auto"


def test_generated_mode_is_normalized_to_safe_runtime_config() -> None:
    service = ModeService()
    base = service.get_mode(AUTO_MODE_KEY)
    generated = GeneratedModeOutput(
        name="Launch Plan!!!",
        description="Plan a launch.",
        required_inputs=["Target user", "Budget"],
        retrieval={"folders": ["Research"], "tags": ["Launch"], "max_chunks": 99},
        research={"web_search_enabled": True, "max_results": 99, "search_depth": "invalid"},
        generation={"concepts_count": 99, "output_format": ["roadmap"]},
        clarification={"max_questions": 99, "question_focus": ["timeline"]},
        refinement={"style_rules": ["Be concrete."]},
        quality_criteria=[
            {"key": "Launch Readiness", "description": "The plan is launch-ready."}
        ],
        save={"output_folder": "/Unsafe", "filename_template": "{date}-{slug}.md"},
    )

    mode = normalize_generated_mode(generated, base)

    assert mode["key"] == "auto-launch-plan"
    assert mode["required_inputs"] == ["target_user", "budget"]
    assert mode["retrieval"]["max_chunks"] == 20
    assert mode["research"]["max_results"] == 10
    assert mode["research"]["search_depth"] == "basic"
    assert mode["generation"]["concepts_count"] == 5
    assert mode["clarification"]["max_questions"] == 5
    assert mode["save"]["output_folder"] == "Generated/Auto/unsafe"
    assert mode["quality_criteria"][0]["key"] == "intent_fit"


def test_generated_mode_accepts_string_quality_criteria() -> None:
    service = ModeService()
    base = service.get_mode(AUTO_MODE_KEY)
    generated = GeneratedModeOutput(
        name="Editorial Brief",
        quality_criteria=[
            "Strong audience fit",
            "Clear point of view",
            "Concrete next step",
        ],
    )

    mode = normalize_generated_mode(generated, base)

    assert mode["quality_criteria"] == [
        {"key": "strong_audience_fit", "description": "Strong audience fit"},
        {"key": "clear_point_of_view", "description": "Clear point of view"},
        {"key": "concrete_next_step", "description": "Concrete next step"},
    ]
