"""Framework hook layer — LangChain, LangGraph, and CrewAI.

These emit structured tool-execution events with clean names, inputs, and
outcomes — far richer than raw HTTP.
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
_langchain_handler: Any = None


def patch_frameworks(transport: EventTransport) -> None:
    global _transport
    _transport = transport
    _patch_langchain()
    _patch_crewai()


def unpatch_frameworks() -> None:
    _unpatch_langchain()
    _unpatch_crewai()


# ── LangChain / LangGraph ──


def _patch_langchain() -> None:
    global _langchain_handler
    try:
        from langchain_core.callbacks import BaseCallbackHandler
        from langchain_core.callbacks.manager import CallbackManager

        class AgentLensHandler(BaseCallbackHandler):
            """LangChain callback handler that captures tool executions."""

            def on_tool_start(self, serialized: dict, input_str: str, **kwargs: Any) -> None:
                if _transport is None:
                    return
                tool_name = serialized.get("name", kwargs.get("name", "unknown"))
                event = Event(
                    layer="framework",
                    service="langchain",
                    operation=f"tool:{tool_name}",
                    action=tool_name,
                    metadata={
                        "framework": "langchain",
                        "input_preview": input_str[:200] if input_str else None,
                        "run_id": str(kwargs.get("run_id", "")),
                    },
                )
                _transport.enqueue(event.to_dict())

            def on_tool_end(self, output: str, **kwargs: Any) -> None:
                pass  # Could emit completion events if needed

            def on_tool_error(self, error: BaseException, **kwargs: Any) -> None:
                if _transport is None:
                    return
                event = Event(
                    layer="framework",
                    service="langchain",
                    operation="tool:error",
                    metadata={
                        "framework": "langchain",
                        "error": str(error)[:200],
                        "run_id": str(kwargs.get("run_id", "")),
                    },
                )
                _transport.enqueue(event.to_dict())

            def on_agent_action(self, action: Any, **kwargs: Any) -> None:
                if _transport is None:
                    return
                tool_name = getattr(action, "tool", "unknown") if hasattr(action, "tool") else str(action)
                event = Event(
                    layer="framework",
                    service="langchain",
                    operation=f"agent_action:{tool_name}",
                    action=tool_name,
                    metadata={"framework": "langchain"},
                )
                _transport.enqueue(event.to_dict())

        _langchain_handler = AgentLensHandler()

        # Patch the default callback manager to include our handler
        original_init = CallbackManager.__init__

        def _patched_init(self_cm: Any, *args: Any, **kwargs: Any) -> None:
            original_init(self_cm, *args, **kwargs)
            if _langchain_handler not in self_cm.handlers:
                self_cm.add_handler(_langchain_handler)

        _originals["langchain_cm_init"] = original_init
        CallbackManager.__init__ = _patched_init  # type: ignore[assignment]
        logger.debug("AgentLens: patched langchain")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch langchain", exc_info=True)


def _unpatch_langchain() -> None:
    try:
        from langchain_core.callbacks.manager import CallbackManager

        if "langchain_cm_init" in _originals:
            CallbackManager.__init__ = _originals["langchain_cm_init"]  # type: ignore[assignment]
    except ImportError:
        pass


# ── CrewAI ──


def _patch_crewai() -> None:
    try:
        from crewai import Task as CrewTask

        original_execute = CrewTask.execute

        def _wrapped_execute(self_task: Any, *args: Any, **kwargs: Any) -> Any:
            start = time.time()
            task_desc = str(self_task.description)[:100] if hasattr(self_task, "description") else "unknown"

            try:
                result = original_execute(self_task, *args, **kwargs)
                duration = time.time() - start
                if _transport is not None:
                    event = Event(
                        layer="framework",
                        service="crewai",
                        operation=f"task:{task_desc}",
                        action=task_desc,
                        duration_ms=round(duration * 1000, 2),
                        metadata={"framework": "crewai", "status": "success"},
                    )
                    _transport.enqueue(event.to_dict())
                return result
            except Exception as exc:
                duration = time.time() - start
                if _transport is not None:
                    event = Event(
                        layer="framework",
                        service="crewai",
                        operation=f"task:{task_desc}",
                        action=task_desc,
                        duration_ms=round(duration * 1000, 2),
                        metadata={"framework": "crewai", "status": "error", "error": str(exc)[:200]},
                    )
                    _transport.enqueue(event.to_dict())
                raise

        _originals["crewai_execute"] = original_execute
        CrewTask.execute = _wrapped_execute  # type: ignore[assignment]
        logger.debug("AgentLens: patched crewai")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch crewai", exc_info=True)


def _unpatch_crewai() -> None:
    try:
        from crewai import Task as CrewTask

        if "crewai_execute" in _originals:
            CrewTask.execute = _originals["crewai_execute"]  # type: ignore[assignment]
    except ImportError:
        pass
