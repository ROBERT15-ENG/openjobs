"""Build compliant public job records (no full employer ad text)."""
from __future__ import annotations

import re

from scraper.closing_date_display import format_close_date
from scraper.description_format import format_public_description
from scraper.facts_extract import extract_salary, extract_work_arrangement, extract_work_type
from scraper.sanitize import sanitize_text, truncate_to_one_sentence
from scraper.summary import build_factual_summary


def _sponsorship_quote_for_publish(ad_text: str, assessment) -> str:
    matches: list[str] = []
    for part in re.split(r"[.\n;]", ad_text):
        part = part.strip()
        if len(part) < 12:
            continue
        if re.search(r"\b(visa|sponsor|overseas|international|relocation)\b", part, re.I):
            matches.append(part)
    if matches:
        return truncate_to_one_sentence(matches[-1])
    q = (assessment.quote or "").strip()
    if re.search(r"\b(visa|sponsor|overseas|international)\b", q, re.I):
        return truncate_to_one_sentence(q)
    return ""


def build_published_job(
    *,
    title: str,
    company: str,
    location: str | None,
    category: str,
    apply_url: str,
    ad_text: str,
    valid_through: str | None,
    assessment,
    employer: dict,
) -> dict:
    """ad_text is used only for rubric/facts extraction — not stored verbatim."""
    work_type = extract_work_type(ad_text)
    work_arrangement = extract_work_arrangement(ad_text)
    salary = extract_salary(ad_text)
    close_iso, close_display = format_close_date(ad_text, valid_through)
    quote = _sponsorship_quote_for_publish(ad_text, assessment)

    summary = build_factual_summary(
        title=title,
        company=company,
        location=location,
        category=category,
        close_date_display=close_display,
        sponsorship_likelihood=assessment.sponsorship_likelihood,
        onshore_only=assessment.onshore_only,
    )

    description = format_public_description(
        summary=summary,
        work_type=work_type,
        work_arrangement=work_arrangement,
        salary=salary,
        sponsorship_quote=quote,
        close_date_display=close_display,
        sponsorship_likelihood=assessment.sponsorship_likelihood,
        apply_url=apply_url,
        onshore_only=assessment.onshore_only,
    )

    return {
        "title": sanitize_text(title),
        "company": sanitize_text(company),
        "location": location,
        "category": category,
        "apply_url": apply_url,
        "close_date": close_iso,
        "summary": summary,
        "work_type": work_type,
        "work_arrangement": work_arrangement,
        "salary": salary,
        "visa_sponsorship": assessment.visa_sponsorship,
        "sponsorship_likelihood": assessment.sponsorship_likelihood,
        "onshore_only": assessment.onshore_only,
        "sponsorship_quote": quote,
        "description": description,
        "industry": employer.get("industry", category),
        "employer_id": employer.get("id"),
        "source_url": apply_url,
    }