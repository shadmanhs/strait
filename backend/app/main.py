"""AgentLens backend — FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.models.base import Base
from app.api import ingest, projects, exposure, snapshots


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="AgentLens",
    description="Read-only agent security observability backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(projects.router)
app.include_router(exposure.router)
app.include_router(snapshots.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.post("/v1/projects/{project_id}/analyze")
async def trigger_analysis(project_id: str):
    """Manually trigger risk analysis for a project."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from app.database import async_session
    from app.engine.risk import run_risk_analysis

    async with async_session() as db:
        findings = await run_risk_analysis(db, project_id)
        return {"findings_created": len(findings)}
