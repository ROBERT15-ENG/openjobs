"""Cap total jobs and per-industry counts."""
from __future__ import annotations

from scraper.constants import MAX_JOBS_PER_INDUSTRY, MAX_JOBS_PER_RUN


def apply_caps(jobs: list[dict], max_total: int = MAX_JOBS_PER_RUN,
               max_per_industry: int = MAX_JOBS_PER_INDUSTRY) -> list[dict]:
    per_industry: dict[str, int] = {}
    out: list[dict] = []
    for job in jobs:
        if len(out) >= max_total:
            break
        industry = job.get("industry") or job.get("category") or "General"
        n = per_industry.get(industry, 0)
        if n >= max_per_industry:
            continue
        per_industry[industry] = n + 1
        out.append(job)
    return out