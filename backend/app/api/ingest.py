"""Ingestion API — accepts event batches from the SDK."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_project_by_api_key
from app.api.schemas import EventBatch, IngestResponse
from app.database import get_db
from app.models import Agent, Credential, AgentCredential, Event, Project
from app.models.base import gen_uuid

logger = logging.getLogger("agentlens.ingest")

router = APIRouter(prefix="/v1", tags=["ingestion"])


@router.post("/events", response_model=IngestResponse)
async def ingest_events(
    batch: EventBatch,
    project: Project = Depends(get_project_by_api_key),
    db: AsyncSession = Depends(get_db),
) -> IngestResponse:
    accepted = 0
    errors = 0

    for ev in batch.events:
        try:
            now = datetime.now(timezone.utc)
            ev_ts = datetime.fromtimestamp(ev.timestamp, tz=timezone.utc)

            # Upsert agent
            agent_id = None
            agent_name = ev.agent_name or _infer_agent_name(ev.layer, ev.service)
            result = await db.execute(
                select(Agent).where(Agent.project_id == project.id, Agent.name == agent_name)
            )
            agent = result.scalar_one_or_none()
            if agent is None:
                agent = Agent(
                    id=gen_uuid(),
                    project_id=project.id,
                    name=agent_name,
                    framework=ev.metadata.get("framework") if ev.metadata else None,
                    first_seen=ev_ts,
                    last_seen=ev_ts,
                )
                db.add(agent)
            else:
                agent.last_seen = ev_ts
                if ev.metadata and ev.metadata.get("framework") and not agent.framework:
                    agent.framework = ev.metadata["framework"]
            agent_id = agent.id

            # Upsert credential
            credential_id = None
            if ev.credential_fingerprint:
                result = await db.execute(
                    select(Credential).where(
                        Credential.project_id == project.id,
                        Credential.fingerprint == ev.credential_fingerprint,
                    )
                )
                cred = result.scalar_one_or_none()
                if cred is None:
                    cred = Credential(
                        id=gen_uuid(),
                        project_id=project.id,
                        fingerprint=ev.credential_fingerprint,
                        kind=ev.credential_kind or "unknown",
                        scopes=ev.credential_scopes,
                        expiry=datetime.fromtimestamp(ev.credential_expiry, tz=timezone.utc)
                        if ev.credential_expiry
                        else None,
                        first_seen=ev_ts,
                        last_seen=ev_ts,
                    )
                    db.add(cred)
                else:
                    cred.last_seen = ev_ts
                    if ev.credential_scopes and not cred.scopes:
                        cred.scopes = ev.credential_scopes
                credential_id = cred.id

                # Upsert agent-credential link
                if agent_id:
                    result = await db.execute(
                        select(AgentCredential).where(
                            AgentCredential.agent_id == agent_id,
                            AgentCredential.credential_id == credential_id,
                        )
                    )
                    ac = result.scalar_one_or_none()
                    if ac is None:
                        ac = AgentCredential(
                            id=gen_uuid(),
                            agent_id=agent_id,
                            credential_id=credential_id,
                            call_count=1,
                            last_used=ev_ts,
                        )
                        db.add(ac)
                    else:
                        ac.call_count += 1
                        ac.last_used = ev_ts

            # Store event
            event = Event(
                id=ev.event_id or gen_uuid(),
                project_id=project.id,
                agent_id=agent_id,
                timestamp=ev_ts,
                layer=ev.layer,
                service=ev.service,
                operation=ev.operation,
                credential_id=credential_id,
                capability_set=ev.capability_set,
                action=ev.action,
                status_code=ev.status_code,
                duration_ms=ev.duration_ms,
                metadata=ev.metadata,
            )
            db.add(event)
            accepted += 1
        except Exception:
            logger.debug("Failed to process event", exc_info=True)
            errors += 1

    await db.commit()
    return IngestResponse(accepted=accepted, errors=errors)


def _infer_agent_name(layer: str, service: str) -> str:
    return f"{layer}:{service}"
