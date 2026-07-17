import hashlib
import math
from typing import Any

from app.core.config import Settings, get_settings
from app.core.errors import AppError


class EmbeddingService:
    batch_size = 64

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    async def embed_text(self, text: str) -> list[float]:
        vectors = await self.embed_documents([text])
        return vectors[0]

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        clean_texts = [text.strip() for text in texts]
        provider = self.settings.default_embedding_provider.lower()

        if provider == "openai" and self.settings.openai_api_key:
            return await self._embed_openai_compatible(
                api_key=self.settings.openai_api_key,
                base_url=None,
                texts=clean_texts,
            )

        if provider == "glm" and self.settings.glm_api_key:
            return await self._embed_openai_compatible(
                api_key=self.settings.glm_api_key,
                base_url=self.settings.glm_base_url,
                texts=clean_texts,
            )

        if provider == "openrouter" and self.settings.openrouter_api_key:
            return await self._embed_openai_compatible(
                api_key=self.settings.openrouter_api_key,
                base_url=self.settings.openrouter_base_url,
                texts=clean_texts,
                default_headers=self._openrouter_headers(),
            )

        if provider not in {"openai", "glm", "openrouter"}:
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "Unsupported embedding provider.",
                details={"provider": provider},
            )

        if not self.settings.enable_dev_llm_fallback:
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "No API key is configured for the selected embedding provider.",
                details={"provider": provider},
            )

        return [self._local_embedding(text) for text in clean_texts]

    async def _embed_openai_compatible(
        self,
        *,
        api_key: str,
        base_url: str | None,
        texts: list[str],
        default_headers: dict[str, str] | None = None,
    ) -> list[list[float]]:
        from openai import AsyncOpenAI

        client_kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url.rstrip("/")
        if default_headers:
            client_kwargs["default_headers"] = default_headers

        client = AsyncOpenAI(**client_kwargs)
        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = [text if text else " " for text in texts[start : start + self.batch_size]]
            response = await client.embeddings.create(
                model=self.settings.default_embedding_model,
                input=batch,
                dimensions=self.settings.default_embedding_dimensions,
            )
            embeddings.extend(list(item.embedding) for item in response.data)
        return embeddings

    def _openrouter_headers(self) -> dict[str, str]:
        headers = {}
        if self.settings.openrouter_site_url:
            headers["HTTP-Referer"] = self.settings.openrouter_site_url
        if self.settings.openrouter_app_name:
            headers["X-Title"] = self.settings.openrouter_app_name
        return headers

    def _local_embedding(self, text: str) -> list[float]:
        dimensions = self.settings.default_embedding_dimensions
        vector = [0.0] * dimensions
        tokens = [token.strip(".,:;!?()[]{}\"'").lower() for token in text.split()]
        for token in tokens:
            if not token:
                continue
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]
