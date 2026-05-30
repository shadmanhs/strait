"""Project management API."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import hash_api_key
from app.api.schemas import ProjectCreate, ProjectOut, ProjectWithKey
from app.database import get_db
from app.models.project import Project
from app.models.base import gen_uuid

router = APIRouter(prefix="/v1/projects", tags=["projects"])


@router.post("", response_model=ProjectWithKey, status_code=status.HTTP_201_CREATED)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
) -> ProjectWithKey:
    raw_key = f"al_{secrets.token_urlsafe(32)}"
    key_hash = hash_api_key(raw_key)
    prefix = raw_key[:8] + "..."

    project = Project(
        id=gen_uuid(),
        name=body.name,
        api_key_hash=key_hash,
        api_key_prefix=prefix,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    return ProjectWithKey(
        id=project.id,
        name=project.name,
        api_key_prefix=project.api_key_prefix,
        created_at=project.created_at,
        api_key=raw_key,
    )


@router.get("", response_model=list[ProjectOut])
async def list_projects(db: AsyncSession = Depends(get_db)) -> list[ProjectOut]:
    result = await db.execute(select(Project).order_by(Project.created_at.desc()))
    return [ProjectOut.model_validate(p) for p in result.scalars().all()]


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)) -> ProjectOut:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ProjectOut.model_validate(project)
