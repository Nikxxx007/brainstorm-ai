from typing import Any

from pydantic import Field

from app.schemas.common import APIModel


class KnowledgeIndexRequest(APIModel):
    path: str | None = None
    force: bool = False


class KnowledgeIndexResponse(APIModel):
    indexed_files: int
    skipped_files: int
    chunks_created: int


class KnowledgeSearchRequest(APIModel):
    query: str = Field(min_length=1)
    mode_key: str
    project_id: str | None = None
    limit: int = Field(default=8, ge=1, le=25)


class KnowledgeChunkRead(APIModel):
    chunk_id: str
    source_id: str
    source_path: str
    title: str | None
    text: str
    score: float
    metadata: dict[str, Any] = {}


class KnowledgeSearchResponse(APIModel):
    chunks: list[KnowledgeChunkRead]
