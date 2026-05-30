"""Project model — each SDK install belongs to a project."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, gen_uuid


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    # Plaintext prefix for display (e.g., "al_abc1...") — NOT the full key
    api_key_prefix: Mapped[str] = mapped_column(String(16), nullable=False)

    agents: Mapped[list["Agent"]] = relationship(back_populates="project", lazy="selectin")  # type: ignore[name-defined] # noqa: F821
