"""Tests for event transport."""

from agentlens.transport import EventTransport


def test_enqueue_and_drain():
    transport = EventTransport(endpoint="http://localhost:8000/v1/events", api_key="test")
    transport.enqueue({"event": "test1"})
    transport.enqueue({"event": "test2"})

    batch = transport._drain()
    assert len(batch) == 2
    assert batch[0]["event"] == "test1"


def test_queue_full():
    transport = EventTransport(endpoint="http://localhost:8000/v1/events", api_key="test")
    transport._queue.maxsize = 2
    transport.enqueue({"event": "1"})
    transport.enqueue({"event": "2"})
    # Should not raise, just drop
    transport.enqueue({"event": "3"})
    assert transport._queue.qsize() == 2


def test_drain_empty():
    transport = EventTransport(endpoint="http://localhost:8000/v1/events", api_key="test")
    batch = transport._drain()
    assert batch == []
