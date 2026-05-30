"""Exposure map and findings API — the aha screen."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import AgentOut, CredentialOut, ExposureMap, FindingOut
from app.database import get_db
from app.models import Agent, Credential, Event, Finding, Project

router = APIRouter(prefix="/v1/projects/{project_id}", tags=["exposure"])


@router.get("/exposure", response_model=ExposureMap)
async def get_exposure_map(project_id: str, db: AsyncSession = Depends(get_db)) -> ExposureMap:
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Agents
    result = await db.execute(select(Agent).where(Agent.project_id == project_id).order_by(Agent.last_seen.desc()))
    agents_db = result.scalars().all()

    agents_out = []
    for agent in agents_db:
        # Aggregate capabilities per agent
        cap_result = await db.execute(
            select(Event.capability_set)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.capability_set.isnot(None))
        )
        all_caps: set[str] = set()
        for row in cap_result:
            if row[0]:
                all_caps.update(row[0])

        # Aggregate used actions
        action_result = await db.execute(
            select(Event.action)
            .where(Event.project_id == project_id, Event.agent_id == agent.id, Event.action.isnot(None))
            .distinct()
        )
        used = [row[0] for row in action_result if row[0]]

        # Credentials for this agent
        cred_ids = [ac.credential_id for ac in agent.credentials]
        creds_out = []
        if cred_ids:
            cred_result = await db.execute(select(Credential).where(Credential.id.in_(cred_ids)))
            creds_out = [CredentialOut.model_validate(c) for c in cred_result.scalars().all()]

        agents_out.append(
            AgentOut(
                id=agent.id,
                name=agent.name,
                framework=agent.framework,
                first_seen=agent.first_seen,
                last_seen=agent.last_seen,
                credentials=creds_out,
                capability_set=sorted(all_caps),
                used_capabilities=sorted(set(used)),
            )
        )

    # All credentials
    result = await db.execute(
        select(Credential).where(Credential.project_id == project_id).order_by(Credential.last_seen.desc())
    )
    all_creds = [CredentialOut.model_validate(c) for c in result.scalars().all()]

    # Findings
    result = await db.execute(
        select(Finding).where(Finding.project_id == project_id).order_by(Finding.first_seen.desc())
    )
    findings = [FindingOut.model_validate(f) for f in result.scalars().all()]

    # Risk summary
    risk_summary: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        if f.status == "open":
            risk_summary[f.severity] = risk_summary.get(f.severity, 0) + 1

    return ExposureMap(
        project_id=project_id,
        agents=agents_out,
        credentials=all_creds,
        findings=findings,
        risk_summary=risk_summary,
    )


@router.get("/findings", response_model=list[FindingOut])
async def list_findings(
    project_id: str,
    status_filter: str | None = None,
    severity: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[FindingOut]:
    query = select(Finding).where(Finding.project_id == project_id)
    if status_filter:
        query = query.where(Finding.status == status_filter)
    if severity:
        query = query.where(Finding.severity == severity)
    query = query.order_by(Finding.first_seen.desc())
    result = await db.execute(query)
    return [FindingOut.model_validate(f) for f in result.scalars().all()]
