from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_session
from app.core.errors import AppError
from app.core.security import ensure_path_inside, resolve_existing_directory
from app.schemas.knowledge import (
    KnowledgeIndexRequest,
    KnowledgeIndexResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)
from app.services.obsidian_service import ObsidianService
from app.services.retrieval_service import RetrievalService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/index", response_model=KnowledgeIndexResponse)
async def index_knowledge(
    payload: KnowledgeIndexRequest,
    session: AsyncSession = Depends(get_session),
) -> KnowledgeIndexResponse:
    settings = get_settings()
    path_value = payload.path or settings.configured_vault_path
    if not path_value:
        raise AppError(
            "KNOWLEDGE_INDEX_FAILED",
            "No vault path was provided and OBSIDIAN_VAULT_PATH is not configured.",
        )

    vault_path = resolve_existing_directory(path_value)
    configured_vault = settings.configured_vault_path
    if configured_vault:
        vault_path = ensure_path_inside(vault_path, Path(configured_vault), code="KNOWLEDGE_INDEX_FAILED")

    stats = await ObsidianService().index_vault(session, vault_path, force=payload.force)
    return KnowledgeIndexResponse(
        indexed_files=stats.indexed_files,
        skipped_files=stats.skipped_files,
        chunks_created=stats.chunks_created,
    )


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    session: AsyncSession = Depends(get_session),
) -> KnowledgeSearchResponse:
    package = await RetrievalService(session=session).retrieve_context(
        query=payload.query,
        mode_key=payload.mode_key,
        project_id=payload.project_id,
        limit=payload.limit,
    )
    return KnowledgeSearchResponse(chunks=package.chunks)
