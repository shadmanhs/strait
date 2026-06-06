"""Many-to-many: which agents used which credential."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, gen_uuid


class AgentCredential(Base):
    __tablename__ = "agent_credentials"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    agent_id: Mapped[str] = mapped_column(String(32), ForeignKey("agents.id"), nullable=False)
    credential_id: Mapped[str] = mapped_column(String(32), ForeignKey("credentials.id"), nullable=False)
    call_count: Mapped[int] = mapped_column(Integer, default=0)
    last_used: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    agent: Mapped["Agent"] = relationship(back_populates="credentials")  # type: ignore[name-defined] # noqa: F821
