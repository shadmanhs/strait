"""Risk analysis engine — five deterministic rules.

Rules first, not ML. A handful of deterministic rules covers the entire aha.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, AgentCredential, Credential, Event, Finding
from app.models.base import gen_uuid

logger = logging.getLogger("agentlens.risk")


async def run_risk_analysis(db: AsyncSession, project_id: str) -> list[Finding]:
    """Run all five risk rules against the current project state."""
    findings: list[Finding] = []
    now = datetime.now(timezone.utc)

    findings.extend(await _check_over_scoped(db, project_id, now))
    findings.extend(await _check_shared_credential(db, project_id, now))
    findings.extend(await _check_long_lived(db, project_id, now))
    findings.extend(await _check_secret_in_prompt(db, project_id, now))
    findings.extend(await _check_unused_sensitive(db, project_id, now))

    for f in findings:
        db.add(f)
    if findings:
        await db.commit()

    return findings


async def _check_over_scoped(db: AsyncSession, project_id: str, now: datetime) -> list[Finding]:
    """Agent has capabilities it never uses — granted >> used."""
    findings: list[Finding] = []

    result = await db.execute(select(Agent).where(Agent.project_id == project_id))
    agents = result.scalars().all()

    for agent in agents:
        cap_result = await db.execute(
            select(Event.capability_set)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.capability_set.isnot(None))
        )
        granted: set[str] = set()
        for row in cap_result:
            if row[0]:
                granted.update(row[0])

        action_result = await db.execute(
            select(Event.action)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.action.isnot(None))
            .distinct()
        )
        used = {row[0] for row in action_result if row[0]}

        unused = granted - used
        if unused and len(unused) > len(granted) * 0.5:
            existing = await _finding_exists(db, project_id, agent.id, "over_scoped")
            if not existing:
                findings.append(
                    Finding(
                        id=gen_uuid(),
                        project_id=project_id,
                        agent_id=agent.id,
                        type="over_scoped",
                        severity="high" if len(unused) > 5 else "medium",
                        detail={
                            "granted": sorted(granted),
                            "used": sorted(used),
                            "unused": sorted(unused),
                            "unused_ratio": round(len(unused) / max(len(granted), 1), 2),
                        },
                        status="open",
                        first_seen=now,
                    )
                )

    return findings


async def _check_shared_credential(db: AsyncSession, project_id: str, now: datetime) -> list[Finding]:
    """Same credential fingerprint used by multiple agents."""
    findings: list[Finding] = []

    result = await db.execute(select(Credential).where(Credential.project_id == project_id))
    creds = result.scalars().all()

    for cred in creds:
        ac_result = await db.execute(
            select(AgentCredential).where(AgentCredential.credential_id == cred.id)
        )
        agent_creds = ac_result.scalars().all()

        if len(agent_creds) > 1:
            existing = await _finding_exists(db, project_id, None, "shared_credential", cred.id)
            if not existing:
                findings.append(
                    Finding(
                        id=gen_uuid(),
                        project_id=project_id,
                        type="shared_credential",
                        severity="high",
                        credential_id=cred.id,
                        detail={
                            "fingerprint": cred.fingerprint,
                            "agent_count": len(agent_creds),
                            "agent_ids": [ac.agent_id for ac in agent_creds],
                        },
                        status="open",
                        first_seen=now,
                    )
                )

    return findings


async def _check_long_lived(db: AsyncSession, project_id: str, now: datetime) -> list[Finding]:
    """JWT credentials that expire more than 90 days from now."""
    findings: list[Finding] = []

    result = await db.execute(
        select(Credential).where(
            Credential.project_id == project_id,
            Credential.kind == "jwt",
            Credential.expiry.isnot(None),
        )
    )
    creds = result.scalars().all()

    for cred in creds:
        if cred.expiry and (cred.expiry - now).days > 90:
            existing = await _finding_exists(db, project_id, None, "long_lived", cred.id)
            if not existing:
                findings.append(
                    Finding(
                        id=gen_uuid(),
                        project_id=project_id,
                        type="long_lived",
                        severity="medium",
                        credential_id=cred.id,
                        detail={
                            "fingerprint": cred.fingerprint,
                            "expires_in_days": (cred.expiry - now).days,
                        },
                        status="open",
                        first_seen=now,
                    )
                )

    return findings


async def _check_secret_in_prompt(db: AsyncSession, project_id: str, now: datetime) -> list[Finding]:
    """Events where findings include secret_in_prompt type."""
    findings: list[Finding] = []

    result = await db.execute(
        select(Event)
        .where(Event.project_id == project_id, Event.finding_refs.isnot(None))
    )
    events = result.scalars().all()

    for event in events:
        if event.finding_refs:
            for ref in event.finding_refs:
                if "secret" in ref.lower():
                    existing = await _finding_exists(db, project_id, event.agent_id, "secret_in_prompt")
                    if not existing:
                        findings.append(
                            Finding(
                                id=gen_uuid(),
                                project_id=project_id,
                                agent_id=event.agent_id,
                                type="secret_in_prompt",
                                severity="critical",
                                detail={"event_id": event.id, "service": event.service},
                                status="open",
                                first_seen=now,
                            )
                        )
                    break

    return findings


async def _check_unused_sensitive(db: AsyncSession, project_id: str, now: datetime) -> list[Finding]:
    """Sensitive capabilities that are granted but never invoked."""
    SENSITIVE_OPS = {"delete", "drop", "remove", "destroy", "admin", "write", "execute", "sudo"}
    findings: list[Finding] = []

    result = await db.execute(select(Agent).where(Agent.project_id == project_id))
    agents = result.scalars().all()

    for agent in agents:
        cap_result = await db.execute(
            select(Event.capability_set)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.capability_set.isnot(None))
        )
        granted: set[str] = set()
        for row in cap_result:
            if row[0]:
                granted.update(row[0])

        action_result = await db.execute(
            select(Event.action)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.action.isnot(None))
            .distinct()
        )
        used = {row[0] for row in action_result if row[0]}

        sensitive_unused = {
            cap for cap in granted - used if any(s in cap.lower() for s in SENSITIVE_OPS)
        }

        if sensitive_unused:
            existing = await _finding_exists(db, project_id, agent.id, "unused_sensitive")
            if not existing:
                findings.append(
                    Finding(
                        id=gen_uuid(),
                        project_id=project_id,
                        agent_id=agent.id,
                        type="unused_sensitive",
                        severity="high",
                        detail={
                            "unused_sensitive_capabilities": sorted(sensitive_unused),
                        },
                        status="open",
                        first_seen=now,
                    )
                )

    return findings


async def _finding_exists(
    db: AsyncSession,
    project_id: str,
    agent_id: str | None,
    finding_type: str,
    credential_id: str | None = None,
) -> bool:
    query = select(Finding).where(
        Finding.project_id == project_id,
        Finding.type == finding_type,
        Finding.status == "open",
    )
    if agent_id:
        query = query.where(Finding.agent_id == agent_id)
    if credential_id:
        query = query.where(Finding.credential_id == credential_id)
    result = await db.execute(query)
    return result.scalar_one_or_none() is not None
