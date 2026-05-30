"""MCP (Model Context Protocol) layer — the growth surface.

Instruments the MCP client to capture the tool list each server advertises
(capability) and every tool call made (action).
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

from agentlens.event import Event
from agentlens.transport import EventTransport

logger = logging.getLogger("agentlens")

_originals: dict[str, Any] = {}
_transport: Optional[EventTransport] = None


def patch_mcp(transport: EventTransport) -> None:
    global _transport
    _transport = transport
    _patch_mcp_client()


def unpatch_mcp() -> None:
    _unpatch_mcp_client()


def _patch_mcp_client() -> None:
    try:
        from mcp import ClientSession

        # Capture tool listing (capability discovery)
        original_list_tools = ClientSession.list_tools

        async def _wrapped_list_tools(self_session: Any, *args: Any, **kwargs: Any) -> Any:
            result = await original_list_tools(self_session, *args, **kwargs)
            if _transport is not None:
                try:
                    tool_names = [t.name for t in result.tools] if hasattr(result, "tools") else []
                    event = Event(
                        layer="mcp",
                        service=_get_server_name(self_session),
                        operation="list_tools",
                        capability_set=tool_names,
                        metadata={"tool_count": len(tool_names)},
                    )
                    _transport.enqueue(event.to_dict())
                except Exception:
                    logger.debug("AgentLens: error capturing MCP tool list", exc_info=True)
            return result

        # Capture tool calls (actions)
        original_call_tool = ClientSession.call_tool

        async def _wrapped_call_tool(self_session: Any, name: str, *args: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                result = await original_call_tool(self_session, name, *args, **kwargs)
                duration = time.time() - start
                if _transport is not None:
                    event = Event(
                        layer="mcp",
                        service=_get_server_name(self_session),
                        operation=f"call_tool:{name}",
                        action=name,
                        duration_ms=round(duration * 1000, 2),
                        metadata={"status": "success"},
                    )
                    _transport.enqueue(event.to_dict())
                return result
            except Exception as exc:
                duration = time.time() - start
                if _transport is not None:
                    event = Event(
                        layer="mcp",
                        service=_get_server_name(self_session),
                        operation=f"call_tool:{name}",
                        action=name,
                        duration_ms=round(duration * 1000, 2),
                        metadata={"status": "error", "error": str(exc)[:200]},
                    )
                    _transport.enqueue(event.to_dict())
                raise

        _originals["mcp_list_tools"] = original_list_tools
        _originals["mcp_call_tool"] = original_call_tool
        ClientSession.list_tools = _wrapped_list_tools  # type: ignore[assignment]
        ClientSession.call_tool = _wrapped_call_tool  # type: ignore[assignment]
        logger.debug("AgentLens: patched mcp")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch mcp", exc_info=True)


def _unpatch_mcp_client() -> None:
    try:
        from mcp import ClientSession

        if "mcp_list_tools" in _originals:
            ClientSession.list_tools = _originals["mcp_list_tools"]  # type: ignore[assignment]
        if "mcp_call_tool" in _originals:
            ClientSession.call_tool = _originals["mcp_call_tool"]  # type: ignore[assignment]
    except ImportError:
        pass


def _get_server_name(session: Any) -> str:
    try:
        if hasattr(session, "_server_info") and session._server_info:
            return session._server_info.name
    except Exception:
        pass
    return "mcp-server"
