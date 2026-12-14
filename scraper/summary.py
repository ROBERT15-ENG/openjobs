"""OpenJobs-authored factual summaries (not copied employer ad text)."""
from __future__ import annotations

from scraper.sanitize import sanitize_text
from scraper.visa_rubric import sponsorship_likelihood_label


def build_factual_summary(
    *,
    title: str,
    company: str,
    location: str | None,
    category: str,
    close_date_display: str | None,
    sponsorship_likelihood: int,
    onshore_only: bool = False,
) -> str:
    """Return 2–4 short sentences for publication."""
    title = sanitize_text(title)
    company = sanitize_text(company)
    location = sanitize_text(location or "location not stated")
    category = sanitize_text(category)

    sentences = [
        (
            f"{company} has an open role titled {title}, categorised under {category} "
            f"with a listed location of {location}."
        ),
        (
            "OpenJobs lists this role because the employer's careers listing includes language "
            "relevant to visa sponsorship or overseas applicants."
        ),
        f'OpenJobs assigns this listing the sponsorship label '
        f'"{sponsorship_likelihood_label(sponsorship_likelihood, onshore_only=onshore_only)}" '
        "based only on that wording.",
    ]
    if close_date_display:
        sentences.append(f"Applications close on {close_date_display} per the employer's listing.")

    return " ".join(sentences[:4])