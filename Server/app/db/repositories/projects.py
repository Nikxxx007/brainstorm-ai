import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.models import Project, WorkflowRun


async def get_project(session: AsyncSession, project_id: uuid.UUID) -> Project:
    project = await session.get(Project, project_id)
    if not project:
        raise AppError("PROJECT_NOT_FOUND", "Project was not found.", status_code=status.HTTP_404_NOT_FOUND)
    return project


async def list_projects(session: AsyncSession) -> list[Project]:
    result = await session.scalars(select(Project).order_by(Project.created_at.desc()))
    return list(result)


async def list_project_runs(session: AsyncSession, project_id: uuid.UUID) -> list[WorkflowRun]:
    await get_project(session, project_id)
    result = await session.scalars(
        select(WorkflowRun)
        .where(WorkflowRun.project_id == project_id)
        .order_by(WorkflowRun.created_at.desc())
    )
    return list(result)
