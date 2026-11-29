#!/usr/bin/env python3
"""Infer datePosted for jobs (display + JSON-LD)."""

from __future__ import annotations

import re
from typing import Any, Mapping

_ISO_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
_POSTED_EN = re.compile(
    r"posted(?:\s+on)?\s+(\d{1,2}\s+\w+\s+20\d{2}|\w+\s+\d{1,2},?\s+20\d{2})",
    re.IGNORECASE,
)


def _month_parse(s: str) -> str | None:
    from datetime import datetime

    for fmt in ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def infer_date_posted(job: Mapping[str, Any]) -> str:
    """
  Return YYYY-MM-DD for schema.org datePosted.
  Prefer explicit posted_at, then patterns in description/search_summary, then created_at.
    """
    posted = job.get("posted_at")
    if posted and len(str(posted)) >= 10:
        return str(posted)[:10]

    for field in ("search_summary", "description"):
        text = job.get(field) or ""
        m = _ISO_DATE.search(text)
        if m:
            return m.group(1)
        m2 = _POSTED_EN.search(text)
        if m2:
            parsed = _month_parse(m2.group(1))
            if parsed:
                return parsed

    created = job.get("created_at") or ""
    return created[:10] if len(created) >= 10 else ""