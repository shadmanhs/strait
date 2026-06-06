"""Snapshot and diff engine — captures exposure state and computes deltas."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, Credential, Finding, Snapshot, Diff
from app.models.base import gen_uuid


async def create_snapshot(
    db: AsyncSession, project_id: str, version_marker: str = "auto"
) -> Snapshot:
    """Capture the current exposure state as a snapshot."""
    now = datetime.now(timezone.utc)

    if version_marker == "auto":
        version_marker = f"snap-{now.strftime('%Y%m%d-%H%M%S')}"

    # Build exposure blob
    blob = await _build_exposure_blob(db, project_id)

    snapshot = Snapshot(
        id=gen_uuid(),
        project_id=project_id,
        version_marker=version_marker,
        timestamp=now,
        exposure_blob=blob,
    )
    db.add(snapshot)
    await db.commit()
    await db.refresh(snapshot)

    # Auto-diff against previous snapshot
    prev_result = await db.execute(
        select(Snapshot)
        .where(Snapshot.project_id == project_id, Snapshot.id != snapshot.id)
        .order_by(Snapshot.timestamp.desc())
        .limit(1)
    )
    prev = prev_result.scalar_one_or_none()
    if prev:
        await compute_diff(db, project_id, prev, snapshot)

    return snapshot


async def compute_diff(
    db: AsyncSession, project_id: str, from_snap: Snapshot, to_snap: Snapshot
) -> Diff:
    """Compute the delta between two snapshots."""
    from_blob = from_snap.exposure_blob
    to_blob = to_snap.exposure_blob

    from_agents = set(from_blob.get("agent_names", []))
    to_agents = set(to_blob.get("agent_names", []))
    from_creds = set(from_blob.get("credential_fingerprints", []))
    to_creds = set(to_blob.get("credential_fingerprints", []))
    from_findings = set(from_blob.get("finding_ids", []))
    to_findings = set(to_blob.get("finding_ids", []))

    added = sorted((to_agents - from_agents) | (to_creds - from_creds))
    removed = sorted((from_agents - to_agents) | (from_creds - to_creds))
    new_findings = sorted(to_findings - from_findings)
    resolved = sorted(from_findings - to_findings)

    diff = Diff(
        id=gen_uuid(),
        project_id=project_id,
        from_snapshot_id=from_snap.id,
        to_snapshot_id=to_snap.id,
        added=added if added else None,
        removed=removed if removed else None,
        new_findings=new_findings if new_findings else None,
        resolved_findings=resolved if resolved else None,
        summary={
            "agents_added": len(to_agents - from_agents),
            "agents_removed": len(from_agents - to_agents),
            "credentials_added": len(to_creds - from_creds),
            "credentials_removed": len(from_creds - to_creds),
            "new_findings": len(new_findings),
            "resolved_findings": len(resolved),
        },
    )
    db.add(diff)
    await db.commit()
    await db.refresh(diff)
    return diff


async def _build_exposure_blob(db: AsyncSession, project_id: str) -> dict[str, Any]:
    """Build a JSON blob of the current exposure state."""
    result = await db.execute(select(Agent).where(Agent.project_id == project_id))
    agents = result.scalars().all()

    result = await db.execute(select(Credential).where(Credential.project_id == project_id))
    creds = result.scalars().all()

    result = await db.execute(
        select(Finding).where(Finding.project_id == project_id, Finding.status == "open")
    )
    findings = result.scalars().all()

    return {
        "agent_count": len(agents),
        "agent_names": [a.name for a in agents],
        "credential_count": len(creds),
        "credential_fingerprints": [c.fingerprint for c in creds],
        "finding_count": len(findings),
        "finding_ids": [f.id for f in findings],
        "finding_types": list({f.type for f in findings}),
        "agents": [
            {
                "id": a.id,
                "name": a.name,
                "framework": a.framework,
                "first_seen": a.first_seen.isoformat(),
                "last_seen": a.last_seen.isoformat(),
            }
            for a in agents
        ],
        "credentials": [
            {
                "id": c.id,
                "fingerprint": c.fingerprint,
                "kind": c.kind,
                "scopes": c.scopes,
            }
            for c in creds
        ],
    }
