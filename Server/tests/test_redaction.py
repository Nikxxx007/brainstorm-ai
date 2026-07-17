from app.core.redaction import REDACTED, redact_text, redact_value


def test_redact_value_masks_sensitive_keys() -> None:
    payload = {
        "OPENAI_API_KEY": "sk-testsecretvalue1234567890",
        "nested": {"password": "correct-horse-battery-staple"},
        "safe": "visible",
    }

    assert redact_value(payload) == {
        "OPENAI_API_KEY": REDACTED,
        "nested": {"password": REDACTED},
        "safe": "visible",
    }


def test_redact_text_masks_inline_credentials() -> None:
    text = (
        "Authorization: Bearer abcdefghijklmnopqrstuvwxyz "
        "OPENROUTER_API_KEY=sk-or-v1-exampleSecretValue1234567890"
    )

    redacted = redact_text(text)

    assert "abcdefghijklmnopqrstuvwxyz" not in redacted
    assert "exampleSecretValue" not in redacted
    assert redacted.count(REDACTED) == 2
