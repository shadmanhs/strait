"""Snapshot and diff API — the per-change loop."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import DiffOut, SnapshotOut
from app.database import get_db
from app.engine.snapshot import create_snapshot, compute_diff
from app.models import Snapshot, Diff, Project
from app.models.base import gen_uuid

router = APIRouter(prefix="/v1/projects/{project_id}", tags=["snapshots"])


@router.post("/snapshots", response_model=SnapshotOut, status_code=status.HTTP_201_CREATED)
async def take_snapshot(
    project_id: str,
    version_marker: str = "auto",
    db: AsyncSession = Depends(get_db),
) -> SnapshotOut:
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    snapshot = await create_snapshot(db, project_id, version_marker)
    return SnapshotOut.model_validate(snapshot)


@router.get("/snapshots", response_model=list[SnapshotOut])
async def list_snapshots(project_id: str, db: AsyncSession = Depends(get_db)) -> list[SnapshotOut]:
    result = await db.execute(
        select(Snapshot).where(Snapshot.project_id == project_id).order_by(Snapshot.timestamp.desc())
    )
    return [SnapshotOut.model_validate(s) for s in result.scalars().all()]


@router.get("/diffs/latest", response_model=DiffOut)
async def get_latest_diff(project_id: str, db: AsyncSession = Depends(get_db)) -> DiffOut:
    result = await db.execute(
        select(Snapshot).where(Snapshot.project_id == project_id).order_by(Snapshot.timestamp.desc()).limit(2)
    )
    snapshots = result.scalars().all()
    if len(snapshots) < 2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Need at least 2 snapshots for a diff")

    to_snap, from_snap = snapshots[0], snapshots[1]
    diff = await compute_diff(db, project_id, from_snap, to_snap)
    return DiffOut.model_validate(diff)


@router.get("/diffs", response_model=list[DiffOut])
async def list_diffs(project_id: str, db: AsyncSession = Depends(get_db)) -> list[DiffOut]:
    result = await db.execute(
        select(Diff).where(Diff.project_id == project_id).order_by(Diff.created_at.desc())
    )
    return [DiffOut.model_validate(d) for d in result.scalars().all()]
