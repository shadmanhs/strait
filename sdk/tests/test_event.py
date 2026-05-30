"""Tests for event model."""

from agentlens.event import Event


def test_event_creation():
    event = Event(layer="http", service="api.example.com", operation="GET /v1/data")
    assert event.layer == "http"
    assert event.service == "api.example.com"
    assert event.event_id is not None
    assert event.timestamp > 0


def test_event_to_dict_strips_none():
    event = Event(layer="http", service="test", operation="GET /")
    d = event.to_dict()
    assert "credential_fingerprint" not in d
    assert "layer" in d
    assert "service" in d


def test_event_with_capabilities():
    event = Event(
        layer="provider",
        service="openai",
        operation="chat.completions.create",
        capability_set=["search", "write_file", "execute_code"],
        action="search",
    )
    d = event.to_dict()
    assert d["capability_set"] == ["search", "write_file", "execute_code"]
    assert d["action"] == "search"
