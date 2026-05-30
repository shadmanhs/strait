"""Client-side credential fingerprinting and analysis.

Raw secrets never leave the machine. We send metadata and hashes only.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import time
from typing import Any, Optional

# Stable per-install salt for fingerprinting — allows detecting "same key across agents"
# without ever transmitting the key itself.
_SALT = os.environ.get("AGENTLENS_SALT", "agentlens-default-salt").encode()


def fingerprint(secret: str) -> str:
    """HMAC-SHA256 fingerprint of a credential. Deterministic per install."""
    return hmac.new(_SALT, secret.encode(), hashlib.sha256).hexdigest()[:16]


def classify_credential(header_value: str) -> dict[str, Any]:
    """Classify an Authorization header value and extract metadata.

    Returns fingerprint, kind, scopes, expiry — never the raw secret.
    """
    result: dict[str, Any] = {"kind": "unknown", "fingerprint": None}

    if not header_value:
        return result

    # Strip scheme prefix
    parts = header_value.split(" ", 1)
    scheme = parts[0].lower() if len(parts) == 2 else ""
    token = parts[1] if len(parts) == 2 else parts[0]

    result["fingerprint"] = fingerprint(token)

    if scheme == "bearer" and _looks_like_jwt(token):
        result["kind"] = "jwt"
        claims = _decode_jwt_claims(token)
        if claims:
            if "scope" in claims:
                result["scopes"] = (
                    claims["scope"].split() if isinstance(claims["scope"], str) else claims["scope"]
                )
            if "scp" in claims:
                result["scopes"] = claims["scp"] if isinstance(claims["scp"], list) else [claims["scp"]]
            if "exp" in claims:
                result["expiry"] = claims["exp"]
                result["long_lived"] = claims["exp"] - time.time() > 86400 * 90
    elif scheme == "bearer":
        result["kind"] = "bearer"
    elif scheme == "basic":
        result["kind"] = "basic"
    elif token.startswith("sk-") or token.startswith("sk_"):
        result["kind"] = "api_key"
    else:
        result["kind"] = "api_key"

    return result


def scan_for_secrets(text: str) -> list[dict[str, str]]:
    """Scan text (e.g. prompt payloads) for leaked secrets.

    Returns metadata about findings, never the secret itself.
    """
    findings: list[dict[str, str]] = []

    patterns = [
        (r"(?:sk-[a-zA-Z0-9]{20,})", "openai_key"),
        (r"(?:sk-ant-[a-zA-Z0-9\-]{20,})", "anthropic_key"),
        (r"(?:AKIA[0-9A-Z]{16})", "aws_access_key"),
        (r"(?:ghp_[a-zA-Z0-9]{36})", "github_pat"),
        (r"(?:gho_[a-zA-Z0-9]{36})", "github_oauth"),
        (r"(?:xoxb-[0-9]{10,13}-[0-9]{10,13}-[a-zA-Z0-9]{24})", "slack_bot_token"),
        (r"(?:eyJ[a-zA-Z0-9_-]{10,}\.eyJ[a-zA-Z0-9_-]{10,})", "jwt_token"),
    ]

    for pattern, secret_type in patterns:
        for match in re.finditer(pattern, text):
            findings.append({
                "type": secret_type,
                "location": f"offset:{match.start()}-{match.end()}",
                "fingerprint": fingerprint(match.group()),
            })

    # Entropy check for high-entropy strings (potential secrets)
    for match in re.finditer(r"[a-zA-Z0-9+/=_\-]{32,}", text):
        candidate = match.group()
        loc = f"offset:{match.start()}-{match.end()}"
        if _shannon_entropy(candidate) > 4.5 and not any(f["location"] == loc for f in findings):
            findings.append({
                "type": "high_entropy_string",
                "location": f"offset:{match.start()}-{match.end()}",
                "fingerprint": fingerprint(candidate),
            })

    return findings


def _looks_like_jwt(token: str) -> bool:
    parts = token.split(".")
    if len(parts) != 3:
        return False
    try:
        _b64decode(parts[0])
        _b64decode(parts[1])
        return True
    except Exception:
        return False


def _decode_jwt_claims(token: str) -> Optional[dict]:
    """Decode JWT claims without verification (we only need metadata)."""
    try:
        parts = token.split(".")
        payload = _b64decode(parts[1])
        return json.loads(payload)
    except Exception:
        return None


def _b64decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s)


def _shannon_entropy(s: str) -> float:
    import math
    from collections import Counter

    if not s:
        return 0.0
    counts = Counter(s)
    length = len(s)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())
