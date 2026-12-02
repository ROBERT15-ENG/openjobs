"""Human-readable close dates for published summaries."""
from __future__ import annotations

from datetime import datetime

from scraper.closing_date import parse_closing_date


def format_close_date(text: str, valid_through: str | None) -> tuple[str | None, str | None]:
    """Return (iso for DB, display for summary)."""
    dt = parse_closing_date(text, valid_through)
    if not dt:
        return None, None
    iso = dt.isoformat()
    display = dt.strftime("%d %B %Y")
    return iso, display