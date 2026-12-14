"""Build OpenJobs public description (summary + key facts, no full ad text)."""
from __future__ import annotations

from scraper.constants import AFFILIATION_DISCLAIMER, DISCLAIMER
from scraper.sanitize import sanitize_text
from scraper.visa_rubric import format_sponsorship_line


def format_public_description(
    *,
    summary: str,
    work_type: str | None,
    work_arrangement: str | None,
    salary: str | None,
    sponsorship_quote: str,
    close_date_display: str | None,
    sponsorship_likelihood: int,
    apply_url: str,
    onshore_only: bool = False,
) -> str:
    facts: list[str] = []
    facts.append(f"Work type: {work_type or 'Not stated in listing'}")
    facts.append(f"Work arrangement: {work_arrangement or 'Not stated in listing'}")
    facts.append(f"Salary: {sanitize_text(salary) if salary else 'Not stated in listing'}")
    if sponsorship_quote:
        facts.append(f"Sponsorship wording: \"{sponsorship_quote}\"")
    if close_date_display:
        facts.append(f"Applications close: {close_date_display}")

    likelihood_line = format_sponsorship_line(
        sponsorship_likelihood, onshore_only=onshore_only
    )
    apply_line = f"Apply on the employer site: {apply_url}"

    parts = [
        summary.strip(),
        "Key facts:\n" + "\n".join(f"- {line}" for line in facts),
        likelihood_line,
        AFFILIATION_DISCLAIMER,
        DISCLAIMER,
        apply_line,
    ]
    return "\n\n".join(p for p in parts if p)


# Backwards-compatible alias for tests that pass raw body (deprecated).
def format_description(
    body: str, likelihood: int, quote: str, apply_url: str, *, onshore_only: bool = False
) -> str:
    return format_public_description(
        summary=(body or "").strip(),
        work_type=None,
        work_arrangement=None,
        salary=None,
        sponsorship_quote=quote,
        close_date_display=None,
        sponsorship_likelihood=likelihood,
        apply_url=apply_url,
        onshore_only=onshore_only,
    )