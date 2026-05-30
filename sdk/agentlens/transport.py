"""Async batched event transport — ships events to the backend without blocking the host."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Optional

logger = logging.getLogger("agentlens")


class EventTransport:
    """Thread-safe, batched, fail-open event shipper."""

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        flush_interval: float = 5.0,
        batch_size: int = 50,
    ) -> None:
        self.endpoint = endpoint
        self.api_key = api_key
        self.flush_interval = flush_interval
        self.batch_size = batch_size
        self._queue: queue.Queue = queue.Queue(maxsize=10_000)
        self._worker: Optional[threading.Thread] = None
        self._stop = threading.Event()

    def enqueue(self, event_dict: dict) -> None:
        try:
            self._queue.put_nowait(event_dict)
        except queue.Full:
            logger.debug("AgentLens event queue full — dropping event")

    def start(self) -> None:
        if self._worker is not None:
            return
        self._stop.clear()
        self._worker = threading.Thread(target=self._run, daemon=True, name="agentlens-transport")
        self._worker.start()

    def stop(self) -> None:
        self._stop.set()
        if self._worker is not None:
            self._worker.join(timeout=10)
            self._worker = None

    def flush(self) -> None:
        batch = self._drain()
        if batch:
            self._send(batch)

    def _run(self) -> None:
        while not self._stop.is_set():
            self._stop.wait(timeout=self.flush_interval)
            batch = self._drain()
            if batch:
                self._send(batch)

    def _drain(self) -> list[dict]:
        batch: list[dict] = []
        while len(batch) < self.batch_size:
            try:
                batch.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return batch

    def _send(self, batch: list[dict]) -> None:
        try:
            import httpx

            with httpx.Client(timeout=10) as client:
                resp = client.post(
                    self.endpoint,
                    json={"events": batch},
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )
                if resp.status_code >= 400:
                    logger.debug("AgentLens: backend returned %s", resp.status_code)
        except Exception:
            logger.debug("AgentLens: failed to ship events", exc_info=True)
