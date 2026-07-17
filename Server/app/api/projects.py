import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.db.models import Project
from app.db.repositories.projects import get_project, list_project_runs, list_projects
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.schemas.run import RunSummary

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead)
async def create_project(payload: ProjectCreate, session: AsyncSession = Depends(get_session)) -> Project:
    project = Project(
        name=payload.name,
        description=payload.description,
        goal=payload.goal,
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


@router.get("", response_model=list[ProjectRead])
async def get_projects(session: AsyncSession = Depends(get_session)) -> list[Project]:
    return await list_projects(session)


@router.get("/{project_id}", response_model=ProjectRead)
async def read_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> Project:
    return await get_project(session, project_id)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    session: AsyncSession = Depends(get_session),
) -> Project:
    project = await get_project(session, project_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(project, field, value)
    await session.commit()
    await session.refresh(project)
    return project


@router.post("/{project_id}/archive", response_model=ProjectRead)
async def archive_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> Project:
    project = await get_project(session, project_id)
    project.status = "archived"
    await session.commit()
    await session.refresh(project)
    return project


@router.get("/{project_id}/runs", response_model=list[RunSummary])
async def get_project_runs(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> list:
    return await list_project_runs(session, project_id)
