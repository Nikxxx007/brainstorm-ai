import os
from dataclasses import asdict, is_dataclass
from typing import Any

from pydantic import BaseModel

from app.core.redaction import REDACTED, is_sensitive_key, redact_text


def summarize_value(value: Any, max_length: int | None = None) -> Any:
    max_length = max_length or _trace_max_chars()
    if isinstance(value, BaseModel):
        return summarize_value(value.model_dump(mode="json"), max_length=max_length)
    if is_dataclass(value) and not isinstance(value, type):
        return summarize_value(asdict(value), max_length=max_length)
    if isinstance(value, dict):
        return {key: summarize_value(item, max_length=max_length) for key, item in value.items()}
    if isinstance(value, list):
        items = value if _trace_full_payloads() else value[:10]
        return [summarize_value(item, max_length=max_length) for item in items]
    if isinstance(value, str):
        return redact_text(value, max_length=max_length)
    if isinstance(value, int | float | bool | None):
        return value
    if isinstance(value, type):
        return value.__name__
    if hasattr(value, "__class__"):
        return f"<{value.__class__.__name__}>"
    return value


def workflow_state_summary(state: dict[str, Any]) -> dict[str, Any]:
    if _trace_full_payloads():
        return _safe_payload(state)

    return {
        "run_id": state.get("run_id"),
        "project_id": state.get("project_id"),
        "mode_key": state.get("mode_key"),
        "workflow_phase": state.get("workflow_phase"),
        "status": state.get("status"),
        "concept_count": len(state.get("concepts") or []),
        "concept_ranking_count": len(state.get("concept_rankings") or []),
        "question_count": len(state.get("questions") or []),
        "retrieved_chunk_count": len(state.get("retrieved_chunks") or []),
        "external_research_needed": state.get("external_research_needed"),
        "web_research_result_count": len(state.get("web_research_results") or []),
        "selected_concept_id": state.get("selected_concept_id"),
        "improvement_count": state.get("improvement_count"),
        "has_final_output": bool(state.get("final_output")),
    }


def trace_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    return summarize_value(_safe_payload(inputs))


def trace_outputs(outputs: Any) -> Any:
    return summarize_value(_safe_payload(outputs))


def _safe_payload(value: Any) -> Any:
    if isinstance(value, dict):
        if "state" in value and isinstance(value["state"], dict):
            payload = {
                key: REDACTED if is_sensitive_key(str(key)) else _safe_payload(item)
                for key, item in value.items()
            }
            payload["state"] = workflow_state_summary(value["state"])
            return payload
        return {
            key: REDACTED if is_sensitive_key(str(key)) else _safe_payload(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_safe_payload(item) for item in value]
    return value


def _looks_secret(key: str) -> bool:
    return is_sensitive_key(key)


def _trace_full_payloads() -> bool:
    return os.getenv("LANGSMITH_TRACE_FULL_PAYLOADS", "false").lower() in {"1", "true", "yes", "on"}


def _trace_max_chars() -> int:
    default = 20_000 if _trace_full_payloads() else 1_200
    raw_value = os.getenv("LANGSMITH_TRACE_MAX_CHARS", str(default))
    try:
        return max(100, int(raw_value))
    except ValueError:
        return default
