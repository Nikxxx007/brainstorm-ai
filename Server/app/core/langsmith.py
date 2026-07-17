import os

from app.core.config import Settings


def configure_langsmith(settings: Settings) -> None:
    tracing_enabled = "true" if settings.langsmith_tracing else "false"
    os.environ["LANGSMITH_TRACING"] = tracing_enabled
    os.environ["LANGCHAIN_TRACING_V2"] = tracing_enabled
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
    os.environ["LANGSMITH_TRACE_FULL_PAYLOADS"] = (
        "true" if settings.langsmith_trace_full_payloads else "false"
    )
    os.environ["LANGSMITH_TRACE_MAX_CHARS"] = str(settings.langsmith_trace_max_chars)

    if settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
