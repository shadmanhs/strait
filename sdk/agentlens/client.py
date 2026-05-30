"""Core client — the entry point for `agentlens.init()`."""

from __future__ import annotations

import atexit
import logging
import os
import threading
from typing import Optional

from agentlens.patches.frameworks import patch_frameworks, unpatch_frameworks
from agentlens.patches.http import patch_http_clients, unpatch_http_clients
from agentlens.patches.mcp import patch_mcp, unpatch_mcp
from agentlens.patches.providers import patch_providers, unpatch_providers
from agentlens.transport import EventTransport

logger = logging.getLogger("agentlens")

_client: Optional[AgentLensClient] = None
_lock = threading.Lock()


class AgentLensClient:
    """Singleton orchestrating instrumentation layers and event transport."""

    def __init__(
        self,
        api_key: str,
        endpoint: str = "https://api.agentlens.dev",
        flush_interval: float = 5.0,
        batch_size: int = 50,
        enabled: bool = True,
    ) -> None:
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/")
        self.enabled = enabled
        self.transport = EventTransport(
            endpoint=f"{self.endpoint}/v1/events",
            api_key=self.api_key,
            flush_interval=flush_interval,
            batch_size=batch_size,
        )
        self._patched = False

    def start(self) -> None:
        if not self.enabled or self._patched:
            return
        try:
            patch_http_clients(self.transport)
            patch_providers(self.transport)
            patch_frameworks(self.transport)
            patch_mcp(self.transport)
            self._patched = True
            self.transport.start()
            atexit.register(self.shutdown)
            logger.info("AgentLens instrumentation active")
        except Exception:
            logger.debug("AgentLens instrumentation failed — running without it", exc_info=True)

    def shutdown(self) -> None:
        if not self._patched:
            return
        try:
            self.transport.flush()
            self.transport.stop()
            unpatch_http_clients()
            unpatch_providers()
            unpatch_frameworks()
            unpatch_mcp()
            self._patched = False
        except Exception:
            logger.debug("AgentLens shutdown error", exc_info=True)


def init(
    api_key: Optional[str] = None,
    endpoint: Optional[str] = None,
    flush_interval: float = 5.0,
    batch_size: int = 50,
    enabled: bool = True,
) -> AgentLensClient:
    """Initialize AgentLens. Call once at startup.

    >>> import agentlens
    >>> agentlens.init(api_key="al_...")
    """
    global _client
    resolved_key = api_key or os.environ.get("AGENTLENS_API_KEY", "")
    resolved_endpoint = endpoint or os.environ.get("AGENTLENS_ENDPOINT", "https://api.agentlens.dev")

    if not resolved_key:
        logger.warning("AgentLens: no API key provided — instrumentation disabled")
        return AgentLensClient(api_key="", enabled=False)

    with _lock:
        if _client is not None:
            return _client
        _client = AgentLensClient(
            api_key=resolved_key,
            endpoint=resolved_endpoint,
            flush_interval=flush_interval,
            batch_size=batch_size,
            enabled=enabled,
        )
        _client.start()
        return _client
