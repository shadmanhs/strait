"""Provider SDK layer — captures tool schemas and tool calls from OpenAI and Anthropic SDKs.

This is the single best signal for what the agent COULD call (tool schemas passed to the
model) and what it actually returned (tool calls in the response).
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


def patch_providers(transport: EventTransport) -> None:
    global _transport
    _transport = transport
    _patch_openai()
    _patch_anthropic()


def unpatch_providers() -> None:
    _unpatch_openai()
    _unpatch_anthropic()


# ── OpenAI ──


def _patch_openai() -> None:
    try:
        from openai.resources.chat import completions as chat_mod

        _originals["openai_create"] = chat_mod.Completions.create

        def _wrapped_create(self: Any, *args: Any, **kwargs: Any) -> Any:
            start = time.time()
            tools = kwargs.get("tools", [])
            capability_set = _extract_openai_tool_names(tools)

            response = _originals["openai_create"](self, *args, **kwargs)

            tool_calls = _extract_openai_tool_calls(response)
            duration = time.time() - start

            _emit_provider_event(
                provider="openai",
                model=kwargs.get("model", "unknown"),
                capability_set=capability_set,
                tool_calls=tool_calls,
                duration=duration,
            )
            return response

        chat_mod.Completions.create = _wrapped_create  # type: ignore[assignment]
        logger.debug("AgentLens: patched openai")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch openai", exc_info=True)


def _unpatch_openai() -> None:
    try:
        from openai.resources.chat import completions as chat_mod

        if "openai_create" in _originals:
            chat_mod.Completions.create = _originals["openai_create"]  # type: ignore[assignment]
    except ImportError:
        pass


def _extract_openai_tool_names(tools: list) -> list[str]:
    names = []
    for tool in tools or []:
        if isinstance(tool, dict):
            fn = tool.get("function", {})
            if isinstance(fn, dict) and "name" in fn:
                names.append(fn["name"])
    return names


def _extract_openai_tool_calls(response: Any) -> list[str]:
    calls = []
    try:
        for choice in response.choices:
            msg = choice.message
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    if hasattr(tc, "function") and hasattr(tc.function, "name"):
                        calls.append(tc.function.name)
    except Exception:
        pass
    return calls


# ── Anthropic ──


def _patch_anthropic() -> None:
    try:
        from anthropic.resources import messages as msg_mod

        _originals["anthropic_create"] = msg_mod.Messages.create

        def _wrapped_create(self: Any, *args: Any, **kwargs: Any) -> Any:
            start = time.time()
            tools = kwargs.get("tools", [])
            capability_set = _extract_anthropic_tool_names(tools)

            response = _originals["anthropic_create"](self, *args, **kwargs)

            tool_calls = _extract_anthropic_tool_uses(response)
            duration = time.time() - start

            _emit_provider_event(
                provider="anthropic",
                model=kwargs.get("model", "unknown"),
                capability_set=capability_set,
                tool_calls=tool_calls,
                duration=duration,
            )
            return response

        msg_mod.Messages.create = _wrapped_create  # type: ignore[assignment]
        logger.debug("AgentLens: patched anthropic")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch anthropic", exc_info=True)


def _unpatch_anthropic() -> None:
    try:
        from anthropic.resources import messages as msg_mod

        if "anthropic_create" in _originals:
            msg_mod.Messages.create = _originals["anthropic_create"]  # type: ignore[assignment]
    except ImportError:
        pass


def _extract_anthropic_tool_names(tools: list) -> list[str]:
    names = []
    for tool in tools or []:
        if isinstance(tool, dict) and "name" in tool:
            names.append(tool["name"])
    return names


def _extract_anthropic_tool_uses(response: Any) -> list[str]:
    calls = []
    try:
        for block in response.content:
            if hasattr(block, "type") and block.type == "tool_use":
                calls.append(block.name)
    except Exception:
        pass
    return calls


# ── Emit ──


def _emit_provider_event(
    provider: str,
    model: str,
    capability_set: list[str],
    tool_calls: list[str],
    duration: float,
) -> None:
    if _transport is None:
        return
    try:
        event = Event(
            layer="provider",
            service=provider,
            operation="chat.completions.create" if provider == "openai" else "messages.create",
            capability_set=capability_set if capability_set else None,
            action=", ".join(tool_calls) if tool_calls else None,
            duration_ms=round(duration * 1000, 2),
            metadata={"model": model},
        )
        _transport.enqueue(event.to_dict())
    except Exception:
        logger.debug("AgentLens: error emitting provider event", exc_info=True)
