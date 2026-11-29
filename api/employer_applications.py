"""Employer applications list — filters, sorting, stage counts."""
from __future__ import annotations

from application_stages import EMPLOYER_STAGES, normalize_stage


def applicant_needs_visa_sponsorship(visa_status: str | None) -> bool:
    if not visa_status or not str(visa_status).strip():
        return False
    s = str(visa_status).strip().lower()
    skip = (
        "citizen",
        "permanent",
        "permanent_resident",
        "pr",
        "no_sponsorship",
        "not_required",
        "none",
        "australian citizen",
    )
    if s in skip or any(s.startswith(p) for p in ("no ", "not ")):
        return False
    return any(k in s for k in ("sponsor", "visa", "work permit", "permit required"))


def stage_filter_sql(stage: str) -> tuple[str, list]:
    s = (stage or "").strip().lower()
    if not s or s == "all":
        return "", []
    if s == "pending":
        return (
            " AND (a.status IN ('pending', 'applied') OR a.status IS NULL OR a.status = '')",
            [],
        )
    if s == "reviewing":
        return " AND a.status IN ('reviewing', 'screening')", []
    if s in EMPLOYER_STAGES:
        return " AND a.status = ?", [s]
    return "", []


def sort_clause(sort: str) -> str:
    s = (sort or "newest").lower()
    if s == "oldest":
        return " ORDER BY datetime(a.applied_at) ASC, a.id ASC"
    if s == "name":
        return " ORDER BY LOWER(COALESCE(u.name, '')) ASC, datetime(a.applied_at) DESC"
    return " ORDER BY datetime(a.applied_at) DESC, a.id DESC"


def compute_stage_counts(rows: list[dict]) -> dict[str, int]:
    counts = {st: 0 for st in EMPLOYER_STAGES}
    for row in rows:
        st = normalize_stage(row.get("status"))
        if st in counts:
            counts[st] += 1
        elif st == "withdrawn":
            pass
    return counts


def employer_row_dict(row, *, timezone: str | None = None) -> dict:
    """Strip ATS score from employer-facing payloads."""
    d = dict(row)
    d.pop("ats_score", None)
    if timezone and d.get("applied_at"):
        try:
            from locale_utils import format_in_tz

            d["applied_at_local"] = format_in_tz(d["applied_at"], timezone)
        except Exception:
            pass
    d["stage"] = normalize_stage(d.get("status"))
    d["is_new"] = not d.get("seen_by_employer_at")
    if d.get("employer_rating") is not None:
        try:
            d["employer_rating"] = int(d["employer_rating"])
        except (TypeError, ValueError):
            d["employer_rating"] = None
    d["visa_needs_sponsorship"] = applicant_needs_visa_sponsorship(d.get("visa_status"))
    return d