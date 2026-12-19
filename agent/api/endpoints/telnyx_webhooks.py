"""Telnyx SMS/MMS webhook endpoint, authenticated with Ed25519 signature verification."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

from agent.api.core.telnyx_auth import verify_telnyx_webhook
from agent.api.core.telnyx_texts import record_inbound_message

router = APIRouter()


@router.post("/webhooks/telnyx/messages")
async def telnyx_messages_webhook(request: Request) -> dict[str, bool]:
    """Receive Telnyx messaging webhooks and persist ``message.received`` idempotently."""
    raw_body = await request.body()
    verify_telnyx_webhook(request, raw_body)
    try:
        payload: Any = json.loads(raw_body)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Webhook payload must be a JSON object")
    data = payload.get("data")
    event_type = data.get("event_type") if isinstance(data, dict) else None
    if event_type == "message.received":
        await asyncio.to_thread(record_inbound_message, payload)
    return {"ok": True}
