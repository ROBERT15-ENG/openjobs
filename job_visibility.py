#!/usr/bin/env python3
"""
Shared definition of which jobs are publicly listable (homepage, sitemap, counts).

Policy for jobs with no expires_at:
  They remain listable only while created_at (or posted_at when set) is within
  MAX_JOB_AGE_DAYS (default 365). See docs/SEO.md.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Any, Mapping

MAX_JOB_AGE_DAYS = int(os.environ.get("MAX_JOB_AGE_DAYS", "365"))


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    s = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        if len(s) >= 10:
            try:
                return datetime.fromisoformat(s[:10] + "T00:00:00")
            except ValueError:
                return None
    return None


def job_anchor_date(job: Mapping[str, Any]) -> datetime | None:
    """Best-effort 'posted' instant for age checks."""
    for key in ("posted_at", "created_at"):
        dt = _parse_dt(job.get(key))
        if dt:
            return dt
    return None


def job_is_expired(job: Mapping[str, Any], now: datetime | None = None) -> bool:
    now = now or datetime.now()
    expires = _parse_dt(job.get("expires_at"))
    if expires and expires <= now:
        return True
    if expires is not None:
        return False
    anchor = job_anchor_date(job)
    if anchor is None:
        return False
    return anchor < now - timedelta(days=MAX_JOB_AGE_DAYS)


def job_is_active_row(job: Mapping[str, Any]) -> bool:
    return bool(job.get("is_active", 0))


def job_is_listable(job: Mapping[str, Any], now: datetime | None = None) -> bool:
    return job_is_active_row(job) and not job_is_expired(job, now)


def active_job_where(now_iso: str) -> tuple[str, list]:
    """
    SQL WHERE fragment (without 'WHERE') plus bound params for listable jobs.
    Uses SQLite datetime() for age comparison on the anchor date.
    """
    cond = """is_active = 1
AND (expires_at IS NULL OR expires_at > ?)
AND (
  expires_at IS NOT NULL
  OR datetime(COALESCE(posted_at, created_at)) > datetime(?, '-' || ? || ' days')
)"""
    return cond, [now_iso, now_iso, str(MAX_JOB_AGE_DAYS)]


def job_publication_status(
    job: Mapping[str, Any] | None, now: datetime | None = None
) -> str:
    """
    'ok' | 'not_found' | 'gone'
    """
    if not job:
        return "not_found"
    if not job_is_active_row(job):
        return "not_found"
    if job_is_expired(job, now):
        return "gone"
    return "ok"