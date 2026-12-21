"""Telnyx webhook Ed25519 signature verification and single-use stream tokens.

Verifies Telnyx webhook signatures over ``f"{timestamp}|" + raw_body`` using
``TELNYX_PUBLIC_KEY`` (base64-encoded 32-byte Ed25519 public key), rejecting
missing, malformed, stale (>300s), or invalid signatures with HTTP 401.

When ``TELNYX_PUBLIC_KEY`` is unset, accepts callers carrying a valid Ren pass
(including ``X-Call-Token``) or direct loopback requests, and logs a one-time
warning so misconfigured deployments remain observable.
"""

from __future__ import annotations

import base64
import binascii
import hmac
import logging
import os
import secrets
import threading
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException, Request, status

from agent.api.core import config as app_config
from agent.api.core.server_pass import has_valid_pass, is_direct_loopback

logger = logging.getLogger(__name__)

WEBHOOK_TOLERANCE_SECONDS = 300
STREAM_TOKEN_TTL_SECONDS = 60.0

_warned_unset_key = False
_warn_lock = threading.Lock()
_tokens_lock = threading.Lock()
_stream_tokens: dict[str, float] = {}


def _configured_public_key() -> str:
    if hasattr(app_config, "TELNYX_PUBLIC_KEY"):
        return str(getattr(app_config, "TELNYX_PUBLIC_KEY") or "").strip()
    return os.getenv("TELNYX_PUBLIC_KEY", "").strip()


def _warn_missing_key_once() -> None:
    global _warned_unset_key
    with _warn_lock:
        if _warned_unset_key:
            return
        _warned_unset_key = True
    logger.warning(
        "TELNYX_PUBLIC_KEY is unset; falling back to Ren pass / direct loopback authentication for Telnyx webhooks"
    )


def verify_telnyx_webhook(request: Request, raw_body: bytes) -> None:
    """Authenticate a Telnyx webhook request against its exact raw body bytes."""
    public_key_b64 = _configured_public_key()
    if not public_key_b64:
        _warn_missing_key_once()
        if has_valid_pass(request, allow_call_token=True) or is_direct_loopback(request):
            return
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Telnyx webhook authentication failed",
        )

    signature_b64 = (request.headers.get("telnyx-signature-ed25519") or "").strip()
    timestamp_raw = (request.headers.get("telnyx-timestamp") or "").strip()
    if not signature_b64 or not timestamp_raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Telnyx webhook signature headers",
        )

    try:
        timestamp_int = int(timestamp_raw)
        timestamp_bytes = timestamp_raw.encode("ascii")
    except (ValueError, UnicodeEncodeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Telnyx webhook timestamp",
        ) from None

    if abs(time.time() - timestamp_int) > WEBHOOK_TOLERANCE_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Stale Telnyx webhook timestamp",
        )

    try:
        key_bytes = base64.b64decode(public_key_b64, validate=True)
        sig_bytes = base64.b64decode(signature_b64, validate=True)
        if len(key_bytes) != 32 or len(sig_bytes) != 64:
            raise ValueError("Invalid Ed25519 key or signature length")
        public_key = Ed25519PublicKey.from_public_bytes(key_bytes)
        public_key.verify(sig_bytes, timestamp_bytes + b"|" + raw_body)
    except (InvalidSignature, ValueError, binascii.Error):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Telnyx webhook signature",
        ) from None


def _evict_expired_locked(now: float) -> None:
    expired = [token for token, expires_at in _stream_tokens.items() if expires_at <= now]
    for token in expired:
        del _stream_tokens[token]


def mint_stream_token(ttl_seconds: float = STREAM_TOKEN_TTL_SECONDS) -> str:
    """Mint a single-use ephemeral token for Telnyx ``<Stream>`` authentication."""
    now = time.monotonic()
    token = secrets.token_urlsafe(32)
    with _tokens_lock:
        _evict_expired_locked(now)
        _stream_tokens[token] = now + max(1.0, float(ttl_seconds))
    return token


def consume_stream_token(token: str | None) -> bool:
    """Consume a single-use stream token. Returns True only once before expiry."""
    if not token or not isinstance(token, str):
        return False
    now = time.monotonic()
    with _tokens_lock:
        _evict_expired_locked(now)
        matched: str | None = None
        for stored in _stream_tokens:
            if hmac.compare_digest(stored, token):
                matched = stored
        if matched is None:
            return False
        expires_at = _stream_tokens.pop(matched)
        return expires_at > now
