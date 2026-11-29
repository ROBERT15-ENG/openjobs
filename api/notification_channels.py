"""Notification channels — email today; SMS/WhatsApp hook for later (e.g. Africa's Talking)."""
from __future__ import annotations

import os


def sms_whatsapp_configured() -> bool:
    return bool(
        os.environ.get("AFRICASTALKING_API_KEY")
        and os.environ.get("AFRICASTALKING_USERNAME")
    )


def queue_sms_or_whatsapp(
    phone_e164: str | None,
    message: str,
    *,
    channel: str = "sms",
) -> bool:
    """Reserved hook — no paid provider wired in this PR."""
    if not phone_e164 or not sms_whatsapp_configured():
        return False
    # Future: Africa's Talking SMS/WhatsApp API
    print(f"[notify] {channel} hook (not sent): {phone_e164[:6]}… len={len(message)}")
    return False


def employer_alert_channels() -> tuple[str, ...]:
    ch = ["email", "in_app"]
    if sms_whatsapp_configured():
        ch.append("sms")
    return tuple(ch)