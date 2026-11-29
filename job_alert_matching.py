"""Match saved search alerts to job rows — pure logic for tests and cron."""
from __future__ import annotations

import re
from typing import Any


def _norm(s: str | None) -> str:
    return (s or '').strip().lower()


def job_matches_alert(alert: dict, job: dict) -> bool:
    """Return True if job satisfies alert criteria (keywords, location, category, visa)."""
    if not job.get('is_active'):
        return False

    keywords = _norm(alert.get('keywords'))
    if keywords:
        hay = ' '.join(
            _norm(job.get(k))
            for k in ('title', 'company', 'description', 'search_summary', 'skills')
        )
        terms = [t for t in re.split(r'[\s,]+', keywords) if t]
        if terms and not all(t in hay for t in terms):
            return False

    loc = _norm(alert.get('location'))
    if loc and loc not in _norm(job.get('location')):
        return False

    cat = _norm(alert.get('category'))
    if cat and cat != _norm(job.get('category')):
        return False

    visa_filter = _norm(alert.get('visa_sponsorship'))
    if visa_filter == 'yes':
        if _norm(job.get('visa_sponsorship')) != 'yes':
            return False

    return True


def filter_jobs_for_alert(alert: dict, jobs: list[dict]) -> list[dict]:
    return [j for j in jobs if job_matches_alert(alert, j)]