"""Employer locale — timezone from country."""
from __future__ import annotations

import datetime

COUNTRY_TZ = {
    "AU": "Australia/Sydney",
    "AUS": "Australia/Sydney",
    "AUSTRALIA": "Australia/Sydney",
    "KE": "Africa/Nairobi",
    "KEN": "Africa/Nairobi",
    "KENYA": "Africa/Nairobi",
}


def employer_timezone(country: str | None) -> str:
    if not country:
        return "UTC"
    return COUNTRY_TZ.get(country.strip().upper(), "UTC")


def format_in_tz(iso: str | None, tz_name: str) -> str:
    if not iso:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso
    try:
        from zoneinfo import ZoneInfo

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        local = dt.astimezone(ZoneInfo(tz_name))
        return local.strftime("%d %b %Y, %H:%M %Z")
    except Exception:
        return dt.isoformat()