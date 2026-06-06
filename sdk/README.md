# AgentLens SDK

Read-only agent security observability — capture what your AI agents can reach, in two lines.

## Install

```bash
pip install agentlens
```

## Quick Start

```python
import agentlens
agentlens.init(api_key="al_...")

# That's it. Run your agent exactly as before.
# AgentLens auto-patches what's present, observes, and ships
# structured events asynchronously. It never blocks your agent.
```

## What It Captures

| Layer | What | Signal |
|-------|------|--------|
| HTTP client | httpx, requests | What the agent touched (services, endpoints). Credential presence and fingerprint. |
| Provider SDK | openai, anthropic | Tool schemas (capability) and tool calls (action). |
| Framework | LangChain, LangGraph, CrewAI | Named tool executions, agent boundaries, success/failure. |
| MCP | Model Context Protocol | Per-server advertised capability, actual tool calls, server identity. |

## Credential Handling

All credential analysis happens **client-side**:

- **Fingerprinting**: HMAC-SHA256 hash of credentials — we detect "same key used by 3 agents" without seeing the key
- **JWT decoding**: Scope and expiry metadata extracted locally, never the token
- **Secret scanning**: Regex + entropy-based detection in prompt payloads, sends `{type, location}` only

## Configuration

```python
agentlens.init(
    api_key="al_...",            # or set AGENTLENS_API_KEY env var
    endpoint="https://...",      # or AGENTLENS_ENDPOINT
    flush_interval=5.0,          # seconds between event flushes
    batch_size=50,               # max events per batch
    enabled=True,                # set False to disable
)
```

## Design Principles

- **Fail-open**: If the backend is down, your agent runs exactly as before
- **Read-only**: We observe, never intercept or modify
- **Client-side secrets**: Raw credentials never leave your machine
- **< 2% overhead**: Async, batched, benchmarked
