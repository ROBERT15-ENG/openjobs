"""Scrape → visa filter → normalize → cap → dedupe."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from scraper.adapters import get_adapter
from scraper.category_map import infer_category
from scraper.closing_date import closes_too_soon
from scraper.constants import MIN_DAYS_UNTIL_CLOSE, USER_AGENT
from scraper.dedupe import dedupe_in_memory, filter_existing, load_existing_keys
from scraper.description_format import format_description
from scraper.http_client import PoliteHttpClient
from scraper.industry_cap import apply_caps
from scraper.location_clean import clean_location
from scraper.robots import RobotsCache
from scraper.visa_rubric import assess_visa_sponsorship


def process_raw_jobs(
    raw_jobs: list,
    employer: dict[str, Any],
    db_path: str | None,
) -> tuple[list[dict], dict[str, int]]:
    stats = {"fetched": len(raw_jobs), "visa_kept": 0, "closed_soon": 0, "excluded_visa": 0}
    kept: list[dict] = []

    for raw in raw_jobs:
        text = f"{raw.title}\n{raw.description}"
        if closes_too_soon(text, raw.valid_through, min_days=MIN_DAYS_UNTIL_CLOSE):
            stats["closed_soon"] += 1
            continue

        assessment = assess_visa_sponsorship(raw.title, raw.description)
        if not assessment.include:
            stats["excluded_visa"] += 1
            continue

        category = infer_category(raw.title, raw.description, employer.get("industry", "General"))
        location = clean_location(raw.location)
        description = format_description(
            raw.description,
            assessment.sponsorship_likelihood,
            assessment.quote,
            raw.apply_url,
        )

        kept.append(
            {
                "title": raw.title,
                "company": raw.company,
                "location": location,
                "category": category,
                "apply_url": raw.apply_url,
                "visa_sponsorship": assessment.visa_sponsorship,
                "sponsorship_likelihood": assessment.sponsorship_likelihood,
                "onshore_only": assessment.onshore_only,
                "sponsorship_quote": assessment.quote,
                "description": description,
                "industry": employer.get("industry", category),
                "employer_id": employer.get("id"),
                "source_url": raw.apply_url,
            }
        )
        stats["visa_kept"] += 1

    kept = dedupe_in_memory(kept)
    if db_path:
        existing = load_existing_keys(db_path)
        before = len(kept)
        kept = filter_existing(kept, existing)
        stats["deduped_db"] = before - len(kept)
    kept = apply_caps(kept)
    return kept, stats


def run_scrape(
    employers: list[dict[str, Any]],
    *,
    per_employer_limit: int = 30,
    db_path: str | None = None,
    client: PoliteHttpClient | None = None,
) -> tuple[list[dict], dict[str, Any]]:
    client = client or PoliteHttpClient()
    robots = RobotsCache(client)
    all_jobs: list[dict] = []
    employer_stats: dict[str, Any] = {}
    errors: list[str] = []

    for employer in employers:
        try:
            adapter = get_adapter(employer.get("adapter", "json_ld_html"), client, robots)
            raw = adapter.fetch_jobs(employer, per_employer_limit)
            jobs, stats = process_raw_jobs(raw, employer, db_path)
            employer_stats[employer["id"]] = stats
            all_jobs.extend(jobs)
        except Exception as exc:  # noqa: BLE001 — collect per-employer failures
            errors.append(f"{employer.get('id')}: {exc}")
            employer_stats[employer.get("id", "?")] = {"error": str(exc)}

    all_jobs = dedupe_in_memory(all_jobs)
    if db_path:
        all_jobs = filter_existing(all_jobs, load_existing_keys(db_path))
    all_jobs = apply_caps(all_jobs)

    meta = {
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "user_agent": USER_AGENT,
        "employer_stats": employer_stats,
        "errors": errors,
        "job_count": len(all_jobs),
    }
    return all_jobs, meta