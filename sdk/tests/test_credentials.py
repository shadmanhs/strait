"""Tests for client-side credential handling."""

import base64
import json
import time

from agentlens.credentials import classify_credential, fingerprint, scan_for_secrets


def test_fingerprint_deterministic():
    fp1 = fingerprint("test-secret")
    fp2 = fingerprint("test-secret")
    assert fp1 == fp2
    assert len(fp1) == 16


def test_fingerprint_different_inputs():
    fp1 = fingerprint("secret-a")
    fp2 = fingerprint("secret-b")
    assert fp1 != fp2


def test_classify_bearer_api_key():
    result = classify_credential("Bearer sk-abc123def456")
    assert result["kind"] == "bearer"
    assert result["fingerprint"] is not None


def test_classify_jwt():
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256"}).encode()).decode().rstrip("=")
    payload = base64.urlsafe_b64encode(
        json.dumps({"scope": "read write", "exp": int(time.time()) + 86400 * 365}).encode()
    ).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(b"fake-signature").decode().rstrip("=")
    jwt_token = f"{header}.{payload}.{sig}"

    result = classify_credential(f"Bearer {jwt_token}")
    assert result["kind"] == "jwt"
    assert result["scopes"] == ["read", "write"]
    assert result["long_lived"] is True
    assert result["fingerprint"] is not None


def test_classify_basic():
    result = classify_credential("Basic dXNlcjpwYXNz")
    assert result["kind"] == "basic"


def test_classify_empty():
    result = classify_credential("")
    assert result["kind"] == "unknown"
    assert result["fingerprint"] is None


def test_scan_openai_key():
    text = "Here is my key: sk-abcdefghijklmnopqrstuvwxyz1234567890"
    findings = scan_for_secrets(text)
    assert len(findings) >= 1
    assert any(f["type"] == "openai_key" for f in findings)


def test_scan_aws_key():
    text = "AWS key: AKIAIOSFODNN7EXAMPLE"
    findings = scan_for_secrets(text)
    assert len(findings) >= 1
    assert any(f["type"] == "aws_access_key" for f in findings)


def test_scan_no_secrets():
    text = "This is a normal prompt with no secrets."
    findings = scan_for_secrets(text)
    assert len(findings) == 0


def test_scan_github_pat():
    text = "Token: ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij"
    findings = scan_for_secrets(text)
    assert any(f["type"] == "github_pat" for f in findings)
