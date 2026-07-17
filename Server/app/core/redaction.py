import re
from typing import Any

REDACTED = "[REDACTED]"

_SENSITIVE_KEY_PARTS = (
    "api_key",
    "apikey",
    "authorization",
    "auth_token",
    "bearer",
    "client_secret",
    "credential",
    "database_url",
    "db_url",
    "dsn",
    "jwt",
    "password",
    "passwd",
    "private_key",
    "refresh_token",
    "secret",
    "session",
    "token",
)

_ASSIGNMENT_RE = re.compile(
    r"(?i)\b("
    r"[a-z0-9_.-]*(?:api[_-]?key|token|secret|password|passwd|private[_-]?key|"
    r"authorization|database[_-]?url|client[_-]?secret|refresh[_-]?token|jwt)"
    r"[a-z0-9_.-]*\s*[:=]\s*)"
    r"([^,\s;&]+)"
)
_AUTH_HEADER_RE = re.compile(
    r"(?i)\b(authorization\s*[:=]\s*)(?:Bearer\s+)?[a-z0-9._~+/=-]{12,}"
)
_BEARER_RE = re.compile(r"(?i)\b(Bearer\s+)[a-z0-9._~+/=-]{12,}")
_TOKEN_PATTERNS = (
    re.compile(r"\bsk-[a-zA-Z0-9_-]{16,}\b"),
    re.compile(r"\bsk-or-v1-[a-zA-Z0-9_-]{16,}\b"),
    re.compile(r"\bgh[pousr]_[a-zA-Z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\b"),
)


def is_sensitive_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(part in normalized for part in _SENSITIVE_KEY_PARTS)


def redact_text(text: str, *, max_length: int | None = None) -> str:
    redacted = _AUTH_HEADER_RE.sub(r"\1" + REDACTED, text)
    redacted = _ASSIGNMENT_RE.sub(r"\1" + REDACTED, redacted)
    redacted = _BEARER_RE.sub(r"\1" + REDACTED, redacted)
    for pattern in _TOKEN_PATTERNS:
        redacted = pattern.sub(REDACTED, redacted)

    if max_length is not None and len(redacted) > max_length:
        return f"{redacted[:max_length]}..."
    return redacted


def redact_value(
    value: Any,
    *,
    key: str | None = None,
    max_string_length: int | None = None,
    max_list_items: int | None = None,
) -> Any:
    if key is not None and is_sensitive_key(key):
        return REDACTED

    if isinstance(value, dict):
        return {
            str(item_key): redact_value(
                item,
                key=str(item_key),
                max_string_length=max_string_length,
                max_list_items=max_list_items,
            )
            for item_key, item in value.items()
        }

    if isinstance(value, list):
        items = value[:max_list_items] if max_list_items is not None else value
        return [
            redact_value(
                item,
                max_string_length=max_string_length,
                max_list_items=max_list_items,
            )
            for item in items
        ]

    if isinstance(value, tuple):
        items = value[:max_list_items] if max_list_items is not None else value
        return [
            redact_value(
                item,
                max_string_length=max_string_length,
                max_list_items=max_list_items,
            )
            for item in items
        ]

    if isinstance(value, str):
        return redact_text(value, max_length=max_string_length)

    return value
