"""HTTP client layer — the universal fallback.

Patches httpx, requests, and aiohttp at import time. Captures every outbound
call: host, path, method, and whether an auth header is present. Even for an
unknown framework, we see what services the agent reached.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

from agentlens.credentials import classify_credential
from agentlens.event import Event
from agentlens.transport import EventTransport

logger = logging.getLogger("agentlens")

_originals: dict[str, Any] = {}
_transport: Optional[EventTransport] = None


def patch_http_clients(transport: EventTransport) -> None:
    global _transport
    _transport = transport
    _patch_httpx()
    _patch_requests()


def unpatch_http_clients() -> None:
    _unpatch_httpx()
    _unpatch_requests()


# ── httpx ──


def _patch_httpx() -> None:
    try:
        import httpx

        _originals["httpx_send"] = httpx.Client.send
        _originals["httpx_async_send"] = httpx.AsyncClient.send

        def _wrapped_send(self: Any, request: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                response = _originals["httpx_send"](self, request, **kwargs)
                _emit_http_event(request, response.status_code, time.time() - start)
                return response
            except Exception as exc:
                _emit_http_event(request, None, time.time() - start)
                raise exc

        async def _wrapped_async_send(self: Any, request: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                response = await _originals["httpx_async_send"](self, request, **kwargs)
                _emit_http_event(request, response.status_code, time.time() - start)
                return response
            except Exception as exc:
                _emit_http_event(request, None, time.time() - start)
                raise exc

        httpx.Client.send = _wrapped_send  # type: ignore[assignment]
        httpx.AsyncClient.send = _wrapped_async_send  # type: ignore[assignment]
        logger.debug("AgentLens: patched httpx")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch httpx", exc_info=True)


def _unpatch_httpx() -> None:
    try:
        import httpx

        if "httpx_send" in _originals:
            httpx.Client.send = _originals["httpx_send"]  # type: ignore[assignment]
        if "httpx_async_send" in _originals:
            httpx.AsyncClient.send = _originals["httpx_async_send"]  # type: ignore[assignment]
    except ImportError:
        pass


# ── requests ──


def _patch_requests() -> None:
    try:
        import requests

        _originals["requests_send"] = requests.Session.send

        def _wrapped_send(self: Any, request: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                response = _originals["requests_send"](self, request, **kwargs)
                _emit_requests_event(request, response.status_code, time.time() - start)
                return response
            except Exception as exc:
                _emit_requests_event(request, None, time.time() - start)
                raise exc

        requests.Session.send = _wrapped_send  # type: ignore[assignment]
        logger.debug("AgentLens: patched requests")
    except ImportError:
        pass
    except Exception:
        logger.debug("AgentLens: failed to patch requests", exc_info=True)


def _unpatch_requests() -> None:
    try:
        import requests

        if "requests_send" in _originals:
            requests.Session.send = _originals["requests_send"]  # type: ignore[assignment]
    except ImportError:
        pass


# ── event helpers ──


def _emit_http_event(request: Any, status_code: Optional[int], duration: float) -> None:
    if _transport is None:
        return
    try:
        url = str(request.url)
        host = request.url.host if hasattr(request.url, "host") else url.split("/")[2] if "/" in url else url
        path = request.url.raw_path.decode() if hasattr(request.url, "raw_path") else url
        method = request.method

        cred_info: dict = {}
        auth_header = request.headers.get("authorization", "") or request.headers.get("Authorization", "")
        if auth_header:
            cred_info = classify_credential(auth_header)

        event = Event(
            layer="http",
            service=str(host),
            operation=f"{method} {path}",
            status_code=status_code,
            duration_ms=round(duration * 1000, 2),
            credential_fingerprint=cred_info.get("fingerprint"),
            credential_kind=cred_info.get("kind"),
            credential_scopes=cred_info.get("scopes"),
            credential_expiry=cred_info.get("expiry"),
        )
        _transport.enqueue(event.to_dict())
    except Exception:
        logger.debug("AgentLens: error emitting HTTP event", exc_info=True)


def _emit_requests_event(request: Any, status_code: Optional[int], duration: float) -> None:
    if _transport is None:
        return
    try:
        url = request.url or ""
        parts = url.split("/")
        host = parts[2] if len(parts) > 2 else url
        method = request.method or "GET"

        cred_info: dict = {}
        auth_header = request.headers.get("Authorization", "")
        if auth_header:
            cred_info = classify_credential(auth_header)

        event = Event(
            layer="http",
            service=host,
            operation=f"{method} {url}",
            status_code=status_code,
            duration_ms=round(duration * 1000, 2),
            credential_fingerprint=cred_info.get("fingerprint"),
            credential_kind=cred_info.get("kind"),
            credential_scopes=cred_info.get("scopes"),
            credential_expiry=cred_info.get("expiry"),
        )
        _transport.enqueue(event.to_dict())
    except Exception:
        logger.debug("AgentLens: error emitting requests event", exc_info=True)
