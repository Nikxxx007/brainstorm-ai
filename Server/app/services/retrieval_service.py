from dataclasses import dataclass
from typing import Any

from langsmith import traceable
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tracing import trace_inputs, trace_outputs
from app.db.models import KnowledgeChunk, KnowledgeSource
from app.services.embedding_service import EmbeddingService
from app.services.mode_service import ModeService


@dataclass
class ContextPackage:
    chunks: list[dict[str, Any]]
    summary: str


class RetrievalService:
    def __init__(
        self,
        session: AsyncSession,
        mode_service: ModeService | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.session = session
        self.mode_service = mode_service or ModeService()
        self.embedding_service = embedding_service or EmbeddingService()

    @traceable(
        run_type="retriever",
        name="knowledge.retrieve_context",
        tags=["knowledge", "retrieval"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def retrieve_context(
        self,
        query: str,
        mode_key: str,
        project_id: str | None = None,
        limit: int = 8,
        mode_config: dict[str, Any] | None = None,
    ) -> ContextPackage:
        mode = mode_config or self.mode_service.get_mode(mode_key)
        retrieval_config = mode.get("retrieval", {})
        effective_limit = min(limit, int(retrieval_config.get("max_chunks") or limit))
        embedding = await self.embedding_service.embed_text(query)

        distance = KnowledgeChunk.embedding.cosine_distance(embedding)
        result = await self.session.execute(
            select(KnowledgeChunk, KnowledgeSource, distance.label("distance"))
            .join(KnowledgeSource, KnowledgeChunk.source_id == KnowledgeSource.id)
            .where(KnowledgeChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(max(effective_limit * 8, 50))
        )
        rows = result.all()

        filtered = self._filter_rows(rows, retrieval_config)
        selected_rows = (filtered or rows)[:effective_limit]
        chunks = [
            self._row_to_chunk(chunk, source, distance_value)
            for chunk, source, distance_value in selected_rows
        ]
        return ContextPackage(chunks=chunks, summary=self._summarize(chunks))

    def _filter_rows(self, rows: list[Any], retrieval_config: dict[str, Any]) -> list[Any]:
        folders = [folder.strip("/").lower() for folder in retrieval_config.get("folders", [])]
        tags = {tag.lower() for tag in retrieval_config.get("tags", [])}
        if not folders and not tags:
            return rows

        filtered = []
        for chunk, source, distance in rows:
            source_path = source.path.lower()
            metadata = chunk.metadata_ or {}
            source_tags = {str(tag).lower() for tag in (source.tags or [])}
            source_tags.update(str(tag).lower() for tag in metadata.get("tags", []) if tag)
            folder_match = any(
                source_path == folder or source_path.startswith(f"{folder}/")
                for folder in folders
            )
            tag_match = bool(tags.intersection(source_tags))
            if folder_match or tag_match:
                filtered.append((chunk, source, distance))
        return filtered

    def _row_to_chunk(
        self,
        chunk: KnowledgeChunk,
        source: KnowledgeSource,
        distance_value: float | None,
    ) -> dict[str, Any]:
        distance_float = float(distance_value or 0)
        return {
            "chunk_id": str(chunk.id),
            "source_id": str(source.id),
            "source_path": source.path,
            "title": source.title,
            "text": chunk.chunk_text,
            "score": max(0.0, 1.0 - distance_float),
            "metadata": chunk.metadata_ or {},
        }

    def _summarize(self, chunks: list[dict[str, Any]], max_chars: int = 12_000) -> str:
        parts = []
        remaining = max_chars
        for chunk in chunks:
            text = chunk["text"].strip()
            prefix = f"Source: {chunk['source_path']}\n"
            snippet = f"{prefix}{text}"
            if len(snippet) > remaining:
                snippet = snippet[:remaining]
            parts.append(snippet)
            remaining -= len(snippet)
            if remaining <= 0:
                break
        return "\n\n---\n\n".join(parts)
