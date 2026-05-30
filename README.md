# AgentLens

**Read-only agent security observability — see what your AI agents can reach, in two lines.**

AgentLens is an instrumentation SDK + backend that turns observed agent behavior into an exposure map and a per-change security diff. Add two lines to your agent code, run it as normal, and within a minute see every agent, the identity it runs as, what it can reach, and where it is exposed.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ Your Agent Process                                      │
│                                                         │
│  import agentlens                                       │
│  agentlens.init(api_key="al_...")                       │
│                                                         │
│  ┌─────────────┐ ┌──────────────┐ ┌──────────────────┐  │
│  │ HTTP Patch   │ │ Provider SDK │ │ Framework Hooks  │  │
│  │ httpx/req    │ │ openai/anthr │ │ langchain/crewai │  │
│  └──────┬───────┘ └──────┬───────┘ └────────┬─────────┘  │
│         └────────────────┼──────────────────┘            │
│                          ▼                               │
│              ┌───────────────────┐                       │
│              │ Credential Engine │  (client-side only)   │
│              │ fingerprint/JWT   │                       │
│              └─────────┬─────────┘                       │
│                        ▼                                 │
│              ┌───────────────────┐                       │
│              │ Event Transport   │  async, batched       │
│              └─────────┬─────────┘                       │
└────────────────────────┼────────────────────────────────┘
                         ▼
              ┌───────────────────┐
              │ Ingestion API     │  FastAPI
              └─────────┬─────────┘
                        ▼
              ┌───────────────────┐
              │ Postgres          │  events, agents, creds
              └─────────┬─────────┘
                        ▼
              ┌───────────────────┐
              │ Risk Engine       │  5 deterministic rules
              │ Snapshot/Diff     │  per-change reports
              └─────────┬─────────┘
                        ▼
              ┌───────────────────┐
              │ Dashboard         │  Next.js
              │ Exposure Map      │
              │ Risk Findings     │
              │ Change Diffs      │
              └───────────────────┘
```

## Components

| Component | Tech | Role |
|-----------|------|------|
| **SDK** | Python 3.9+ | Auto-patches HTTP, provider SDKs, frameworks, MCP. Credential fingerprinting, secret scanning — all client-side. Open source. |
| **Ingestion API** | FastAPI | Authenticates by API key, validates and writes event stream. |
| **Event Store** | Postgres | Append-only structured events with jsonb. |
| **Risk Engine** | Python | Five deterministic rules: over-scoped, shared credential, long-lived token, secret-in-prompt, unused sensitive capability. |
| **Snapshot/Diff** | Python | Captures exposure state at version markers, computes deltas. |
| **Dashboard** | Next.js + Tailwind | Exposure map, risk findings, per-change diff view. |

## Quick Start

### 1. Start infrastructure

```bash
docker compose up -d
```

### 2. Start the backend

```bash
cd backend
pip install -e .
uvicorn app.main:app --reload --port 8000
```

### 3. Start the dashboard

```bash
cd dashboard
npm install
npm run dev
```

### 4. Create a project

Visit `http://localhost:3000`, create a project, and copy the API key.

### 5. Instrument your agent

```python
import agentlens
agentlens.init(api_key="al_your_key_here")

# Run your agent as normal — AgentLens observes silently
```

## Risk Rules

| Rule | Severity | What It Catches |
|------|----------|-----------------|
| **Over-scoped** | High | Agent has capabilities it never uses (granted >> used) |
| **Shared credential** | High | Same credential fingerprint used by multiple agents |
| **Long-lived** | Medium | JWT tokens expiring 90+ days from now |
| **Secret in prompt** | Critical | Secrets detected in prompt payloads |
| **Unused sensitive** | High | Sensitive capabilities (delete, admin, etc.) granted but never invoked |

## Design Principles

1. **Read-only, fail-open, non-blocking** — The SDK observes. It never blocks or slows an agent.
2. **Raw secrets never leave the machine** — Fingerprinting, JWT decode, and secret scanning are all client-side.
3. **HTTP layer is the universal fallback** — Even for unknown frameworks, we capture something useful.
4. **Open-source SDK, closed backend** — The Sentry/PostHog model.

## Project Structure

```
agentlens/
├── sdk/                    # Python SDK (open source)
│   ├── agentlens/
│   │   ├── client.py       # init() entry point
│   │   ├── transport.py    # Async event shipping
│   │   ├── credentials.py  # Client-side fingerprinting
│   │   ├── event.py        # Event model
│   │   └── patches/        # Four instrumentation layers
│   │       ├── http.py     # httpx, requests
│   │       ├── providers.py # openai, anthropic
│   │       ├── frameworks.py # langchain, crewai
│   │       └── mcp.py      # MCP client
│   └── pyproject.toml
├── backend/                # FastAPI backend
│   ├── app/
│   │   ├── main.py         # FastAPI app
│   │   ├── api/            # Routes (ingest, projects, exposure, snapshots)
│   │   ├── models/         # SQLAlchemy models
│   │   └── engine/         # Risk analysis + snapshot/diff
│   └── pyproject.toml
├── dashboard/              # Next.js dashboard
│   ├── app/                # App router pages
│   ├── components/         # UI components
│   └── lib/                # API client
├── docker-compose.yml      # Postgres + Redis
└── README.md
```

## License

SDK: MIT. Backend and Dashboard: Proprietary.
