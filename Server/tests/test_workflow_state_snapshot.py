from app.core.errors import AppError
from app.workflows.creative_workflow import CreativeWorkflowEngine


def test_serializable_state_compacts_large_runtime_data() -> None:
    engine = object.__new__(CreativeWorkflowEngine)
    state = {
        "run_id": "run-id",
        "retrieved_chunks": [{"text": "x" * 50_000}],
        "web_research_results": [{"content": "y" * 50_000}],
        "web_research_summary": "z" * 50_000,
        "concepts": [
            {
                "id": "concept-id",
                "title": "Title",
                "content": "c" * 50_000,
            }
        ],
        "errors": [],
    }

    snapshot = engine._serializable_state(state)

    assert snapshot["retrieved_chunks"] == []
    assert snapshot["web_research_results"] == []
    assert len(snapshot["web_research_summary"]) == 12_000
    assert len(snapshot["concepts"][0]["content"]) == 2_000
    assert "errors" not in snapshot


def test_error_record_preserves_app_error_details() -> None:
    engine = object.__new__(CreativeWorkflowEngine)
    error = AppError(
        "LLM_PROVIDER_ERROR",
        "LLM provider returned no completion choices.",
        status_code=502,
        details={
            "model": "openrouter/owl-alpha",
            "provider_response": {
                "error": {"message": "No endpoints found."},
                "large": "x" * 50_000,
            },
        },
    )

    record = engine._error_record(error)

    assert record["type"] == "AppError"
    assert record["message"] == "LLM provider returned no completion choices."
    assert record["code"] == "LLM_PROVIDER_ERROR"
    assert record["details"]["model"] == "openrouter/owl-alpha"
    assert record["details"]["provider_response"]["error"]["message"] == "No endpoints found."
    assert len(record["details"]["provider_response"]["large"]) == 12_000
