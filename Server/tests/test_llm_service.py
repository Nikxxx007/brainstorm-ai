from types import SimpleNamespace

import pytest

from app.core.errors import AppError
from app.services.llm_service import LLMService


class EmptyChoicesResponse:
    choices = None

    def model_dump(self, *, mode: str, exclude_none: bool) -> dict:
        return {
            "id": "provider-response-id",
            "object": "chat.completion",
            "choices": None,
            "error": {"message": "Provider returned no route."},
        }


def test_chat_completion_content_raises_provider_error_when_choices_missing() -> None:
    service = LLMService(settings=SimpleNamespace())

    with pytest.raises(AppError) as error:
        service._chat_completion_content(EmptyChoicesResponse(), model="openrouter/owl-alpha")

    assert error.value.code == "LLM_PROVIDER_ERROR"
    assert error.value.status_code == 502
    assert error.value.details["model"] == "openrouter/owl-alpha"
    assert (
        error.value.details["provider_response"]["error"]["message"]
        == "Provider returned no route."
    )


def test_chat_completion_content_returns_first_message_content() -> None:
    service = LLMService(settings=SimpleNamespace())
    response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content='{"ok": true}'),
                finish_reason="stop",
            )
        ]
    )

    assert service._chat_completion_content(response, model="test-model") == '{"ok": true}'


def test_max_output_tokens_is_bounded() -> None:
    assert (
        LLMService(settings=SimpleNamespace(default_max_output_tokens=100_000))._max_output_tokens()
        == 8192
    )
    assert (
        LLMService(settings=SimpleNamespace(default_max_output_tokens=10))._max_output_tokens()
        == 256
    )
    assert (
        LLMService(settings=SimpleNamespace(default_max_output_tokens="bad"))._max_output_tokens()
        == 4096
    )
