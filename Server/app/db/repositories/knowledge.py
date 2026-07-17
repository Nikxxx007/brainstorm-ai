from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import KnowledgeSource


async def get_source_by_path(session: AsyncSession, path: str) -> KnowledgeSource | None:
    result = await session.scalars(select(KnowledgeSource).where(KnowledgeSource.path == path))
    return result.first()
