"""Event model — append-only structured events from the SDK."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, gen_uuid


class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), nullable=False, index=True)
    agent_id: Mapped[Optional[str]] = mapped_column(String(32), ForeignKey("agents.id"), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    layer: Mapped[str] = mapped_column(String(16), nullable=False)  # http | provider | framework | mcp
    service: Mapped[str] = mapped_column(String(255), nullable=False)
    operation: Mapped[str] = mapped_column(String(512), nullable=False)
    credential_id: Mapped[Optional[str]] = mapped_column(String(32), ForeignKey("credentials.id"), nullable=True)
    capability_set: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
    action: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    finding_refs: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String), nullable=True)
