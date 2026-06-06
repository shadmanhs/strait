"""Pydantic schemas for the API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Ingestion ──


class EventIn(BaseModel):
    event_id: str
    layer: str
    service: str
    operation: str
    timestamp: float
    agent_name: Optional[str] = None
    credential_fingerprint: Optional[str] = None
    credential_kind: Optional[str] = None
    credential_scopes: Optional[list[str]] = None
    credential_expiry: Optional[float] = None
    capability_set: Optional[list[str]] = None
    action: Optional[str] = None
    status_code: Optional[int] = None
    duration_ms: Optional[float] = None
    metadata: Optional[dict[str, Any]] = None
    findings: Optional[list[dict[str, Any]]] = None


class EventBatch(BaseModel):
    events: list[EventIn]


class IngestResponse(BaseModel):
    accepted: int
    errors: int = 0


# ── Projects ──


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class ProjectOut(BaseModel):
    id: str
    name: str
    api_key_prefix: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectWithKey(ProjectOut):
    api_key: str  # only returned once at creation


# ── Exposure / Dashboard ──


class AgentOut(BaseModel):
    id: str
    name: str
    framework: Optional[str] = None
    first_seen: datetime
    last_seen: datetime
    credentials: list[CredentialOut] = []
    capability_set: list[str] = []
    used_capabilities: list[str] = []

    model_config = {"from_attributes": True}


class CredentialOut(BaseModel):
    id: str
    fingerprint: str
    kind: str
    scopes: Optional[list[str]] = None
    expiry: Optional[datetime] = None
    first_seen: datetime
    last_seen: datetime

    model_config = {"from_attributes": True}


class FindingOut(BaseModel):
    id: str
    type: str
    severity: str
    detail: Optional[dict[str, Any]] = None
    agent_id: Optional[str] = None
    credential_id: Optional[str] = None
    status: str
    first_seen: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class ExposureMap(BaseModel):
    project_id: str
    agents: list[AgentOut]
    credentials: list[CredentialOut]
    findings: list[FindingOut]
    risk_summary: dict[str, int]


class SnapshotOut(BaseModel):
    id: str
    version_marker: str
    timestamp: datetime
    exposure_blob: dict[str, Any]

    model_config = {"from_attributes": True}


class DiffOut(BaseModel):
    id: str
    from_snapshot_id: str
    to_snapshot_id: str
    added: Optional[list[str]] = None
    removed: Optional[list[str]] = None
    new_findings: Optional[list[str]] = None
    resolved_findings: Optional[list[str]] = None
    summary: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True}
