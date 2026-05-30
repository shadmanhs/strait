"""Structured event model shared between SDK and backend."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class Event:
    """A single instrumentation event captured by the SDK."""

    layer: str  # http | provider | framework | mcp
    service: str  # target host or provider name
    operation: str  # method+path, tool name, etc.
    timestamp: float = field(default_factory=time.time)
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    agent_name: Optional[str] = None
    credential_fingerprint: Optional[str] = None
    credential_kind: Optional[str] = None  # jwt | api_key | oauth | bearer
    credential_scopes: Optional[list[str]] = None
    credential_expiry: Optional[float] = None
    capability_set: Optional[list[str]] = None  # tools/functions available
    action: Optional[str] = None  # what was actually invoked
    status_code: Optional[int] = None
    duration_ms: Optional[float] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    findings: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        # Strip None values to keep payloads small
        return {k: v for k, v in d.items() if v is not None}
