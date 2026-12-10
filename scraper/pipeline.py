"""Scrape → visa filter → normalize → cap → dedupe."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from scraper.adapters import get_adapter
from scraper.category_map import infer_category
from scraper.closing_date import closes_too_soon
from scraper.constants import MIN_DAYS_UNTIL_CLOSE, USER_AGENT
from scraper.dedupe import dedupe_in_memory, filter_existing, load_existing_keys
from scraper.denylist import filter_denied, load_denylist
from scraper.employer_policy import scrape_allowed
from scraper.facts_extract import extract_salary, extract_work_arrangement, extract_work_type
from scraper.http_client import PoliteHttpClient
from scraper.industry_cap import apply_caps
from scraper.location_clean import clean_location
from scraper.publish import build_published_job
from scraper.reconcile import reconcile_imported_jobs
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
        ad_text = f"{raw.title}\n{raw.description}"
        if closes_too_soon(ad_text, raw.valid_through, min_days=MIN_DAYS_UNTIL_CLOSE):
            stats["closed_soon"] += 1
            continue

        assessment = assess_visa_sponsorship(raw.title, raw.description)
        if not assessment.include:
            stats["excluded_visa"] += 1
            continue

        category = infer_category(raw.title, raw.description, employer.get("industry", "General"))
        location = clean_location(raw.location)
        merged_ad = ad_text
        if raw.work_type and raw.work_type not in merged_ad:
            merged_ad += f"\n{raw.work_type}"
        if raw.salary_text:
            merged_ad += f"\n{raw.salary_text}"

        published = build_published_job(
            title=raw.title,
            company=raw.company,
            location=location,
            category=category,
            apply_url=raw.apply_url,
            ad_text=merged_ad,
            valid_through=raw.valid_through,
            assessment=assessment,
            employer=employer,
        )
        if raw.work_type and not published.get("work_type"):
            published["work_type"] = raw.work_type
        if raw.work_arrangement and not published.get("work_arrangement"):
            published["work_arrangement"] = raw.work_arrangement
        if raw.salary_text and not published.get("salary"):
            published["salary"] = raw.salary_text
        if not published.get("work_type"):
            published["work_type"] = extract_work_type(merged_ad)
        if not published.get("work_arrangement"):
            published["work_arrangement"] = extract_work_arrangement(merged_ad)
        if not published.get("salary"):
            published["salary"] = extract_salary(merged_ad)

        kept.append(published)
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
    denylist_path: str | None = None,
) -> tuple[list[dict], dict[str, Any]]:
    client = client or PoliteHttpClient()
    robots = RobotsCache(client)
    denylist = load_denylist(denylist_path)
    all_jobs: list[dict] = []
    employer_stats: dict[str, Any] = {}
    errors: list[str] = []
    skipped_tos: list[str] = []

    if db_path:
        employer_stats["reconcile"] = reconcile_imported_jobs(
            db_path, client=client, denylist_path=denylist_path
        )

    for employer in employers:
        allowed, reason = scrape_allowed(employer)
        if not allowed:
            skipped_tos.append(f"{employer.get('id')}: {reason}")
            employer_stats[employer["id"]] = {"skipped_tos": reason}
            continue
        try:
            adapter = get_adapter(employer.get("adapter", "json_ld_html"), client, robots)
            if robots.host_status(employer["careers_url"]) == "closed":
                employer_stats[employer["id"]] = {"skipped_robots_closed": True}
                continue
            raw = adapter.fetch_jobs(employer, per_employer_limit)
            jobs, stats = process_raw_jobs(raw, employer, db_path)
            jobs = filter_denied(jobs, denylist)
            employer_stats[employer["id"]] = stats
            all_jobs.extend(jobs)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{employer.get('id')}: {exc}")
            employer_stats[employer.get("id", "?")] = {"error": str(exc)}

    all_jobs = dedupe_in_memory(all_jobs)
    all_jobs = filter_denied(all_jobs, denylist)
    if db_path:
        all_jobs = filter_existing(all_jobs, load_existing_keys(db_path))
    all_jobs = apply_caps(all_jobs)

    meta = {
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "user_agent": USER_AGENT,
        "employer_stats": employer_stats,
        "skipped_tos": skipped_tos,
        "errors": errors,
        "job_count": len(all_jobs),
    }
    return all_jobs, meta