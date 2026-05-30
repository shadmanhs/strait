"""Snapshot and Diff models for the per-change loop."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, gen_uuid


class Snapshot(Base, TimestampMixin):
    __tablename__ = "snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), nullable=False, index=True)
    version_marker: Mapped[str] = mapped_column(String(128), nullable=False)  # git sha / deploy id / time
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    exposure_blob: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class Diff(Base, TimestampMixin):
    __tablename__ = "diffs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), nullable=False, index=True)
    from_snapshot_id: Mapped[str] = mapped_column(String(32), ForeignKey("snapshots.id"), nullable=False)
    to_snapshot_id: Mapped[str] = mapped_column(String(32), ForeignKey("snapshots.id"), nullable=False)
    added: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    removed: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    new_findings: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    resolved_findings: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    summary: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
