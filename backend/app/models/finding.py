"""Finding model — risk findings from the analysis engine."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, gen_uuid


class Finding(Base, TimestampMixin):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), nullable=False, index=True)
    agent_id: Mapped[Optional[str]] = mapped_column(String(32), ForeignKey("agents.id"), nullable=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    # over_scoped | shared_credential | long_lived | secret_in_prompt | unused_sensitive
    severity: Mapped[str] = mapped_column(String(16), nullable=False)  # critical | high | medium | low
    detail: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    credential_id: Mapped[Optional[str]] = mapped_column(String(32), ForeignKey("credentials.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")  # open | resolved
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
