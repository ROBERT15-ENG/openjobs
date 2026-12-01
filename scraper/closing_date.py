"""Skip listings that close within N days."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Optional


def _parse_iso(value: str) -> Optional[datetime]:
    value = value.strip()
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


_CLOSING_PATTERNS = [
    re.compile(r"applications?\s+close[s]?\s*(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", re.I),
    re.compile(r"closing\s+date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", re.I),
]


def parse_closing_date(text: str, valid_through: str | None = None) -> Optional[datetime]:
    if valid_through:
        dt = _parse_iso(valid_through)
        if dt:
            return dt
    for pat in _CLOSING_PATTERNS:
        m = pat.search(text or "")
        if not m:
            continue
        raw = m.group(1)
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                d = datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
                return d
            except ValueError:
                continue
    return None


def closes_too_soon(
    text: str,
    valid_through: str | None,
    *,
    min_days: int,
    now: datetime | None = None,
) -> bool:
    now = now or datetime.now(timezone.utc)
    close = parse_closing_date(text, valid_through)
    if close is None:
        return False
    return close <= now + timedelta(days=min_days)