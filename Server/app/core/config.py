from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="development", alias="APP_ENV")
    app_name: str = Field(default="ai-creative-workflow-backend", alias="APP_NAME")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    cors_enabled: bool = Field(default=True, alias="CORS_ENABLED")
    cors_allowed_origins: str = Field(
        default="http://localhost:3000,http://localhost:3001,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:3001,http://127.0.0.1:5173",
        alias="CORS_ALLOWED_ORIGINS",
    )
    cors_allow_credentials: bool = Field(default=True, alias="CORS_ALLOW_CREDENTIALS")

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/creative_ai",
        alias="DATABASE_URL",
    )

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    glm_api_key: str | None = Field(default=None, alias="GLM_API_KEY")
    glm_base_url: str = Field(
        default="https://open.bigmodel.cn/api/paas/v4",
        alias="GLM_BASE_URL",
    )
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        alias="OPENROUTER_BASE_URL",
    )
    openrouter_site_url: str | None = Field(default=None, alias="OPENROUTER_SITE_URL")
    openrouter_app_name: str | None = Field(default=None, alias="OPENROUTER_APP_NAME")

    default_llm_provider: str = Field(default="openai", alias="DEFAULT_LLM_PROVIDER")
    default_text_model: str = Field(default="gpt-4.1-mini", alias="DEFAULT_TEXT_MODEL")
    default_max_output_tokens: int = Field(default=4096, alias="DEFAULT_MAX_OUTPUT_TOKENS")
    default_embedding_provider: str = Field(default="openai", alias="DEFAULT_EMBEDDING_PROVIDER")
    default_embedding_model: str = Field(
        default="text-embedding-3-small", alias="DEFAULT_EMBEDDING_MODEL"
    )
    default_embedding_dimensions: int = Field(default=1536, alias="DEFAULT_EMBEDDING_DIMENSIONS")

    obsidian_vault_path: Path = Field(default=Path("/path/to/obsidian/vault"), alias="OBSIDIAN_VAULT_PATH")
    generated_outputs_path: Path = Field(
        default=Path("/path/to/obsidian/vault/Generated"), alias="GENERATED_OUTPUTS_PATH"
    )

    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: str | None = Field(default=None, alias="LANGSMITH_API_KEY")
    langsmith_endpoint: str = Field(default="https://api.smith.langchain.com", alias="LANGSMITH_ENDPOINT")
    langsmith_project: str = Field(default="ai-creative-workflow", alias="LANGSMITH_PROJECT")
    langsmith_trace_full_payloads: bool = Field(default=False, alias="LANGSMITH_TRACE_FULL_PAYLOADS")
    langsmith_trace_max_chars: int = Field(default=1_200, alias="LANGSMITH_TRACE_MAX_CHARS")

    web_research_enabled: bool = Field(default=False, alias="WEB_RESEARCH_ENABLED")
    web_search_provider: str = Field(default="tavily", alias="WEB_SEARCH_PROVIDER")
    tavily_api_key: str | None = Field(default=None, alias="TAVILY_API_KEY")
    tavily_search_url: str = Field(default="https://api.tavily.com/search", alias="TAVILY_SEARCH_URL")
    web_search_max_results: int = Field(default=5, alias="WEB_SEARCH_MAX_RESULTS")
    web_search_timeout_seconds: int = Field(default=30, alias="WEB_SEARCH_TIMEOUT_SECONDS")

    max_retrieved_chunks: int = Field(default=8, alias="MAX_RETRIEVED_CHUNKS")
    max_context_tokens: int = Field(default=10_000, alias="MAX_CONTEXT_TOKENS")
    enable_dev_llm_fallback: bool = Field(default=True, alias="ENABLE_DEV_LLM_FALLBACK")

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() in {"development", "dev", "local", "test"}

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def configured_vault_path(self) -> Path | None:
        if str(self.obsidian_vault_path).startswith("/path/to/"):
            return None
        return self.obsidian_vault_path

    @property
    def configured_generated_outputs_path(self) -> Path | None:
        if str(self.generated_outputs_path).startswith("/path/to/"):
            return None
        return self.generated_outputs_path


@lru_cache
def get_settings() -> Settings:
    return Settings()
