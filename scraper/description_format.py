"""Build OpenJobs import description footer (likelihood, disclaimer, apply URL)."""
from __future__ import annotations

from scraper.constants import DISCLAIMER


def format_description(body: str, likelihood: int, quote: str, apply_url: str) -> str:
    body = (body or "").strip()
    likelihood_line = (
        f"Sponsorship likelihood: {likelihood}/100 — \"{quote}\"" if quote else
        f"Sponsorship likelihood: {likelihood}/100"
    )
    apply_line = f"Apply on the employer site: {apply_url}"
    parts = [p for p in [body, likelihood_line, DISCLAIMER, apply_line] if p]
    return "\n\n".join(parts)