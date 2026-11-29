"""Shared job helpers — featured window and visa sponsorship values."""
import datetime
import re

VISA_VALUES = frozenset({'yes', 'no', 'unknown'})


def normalize_visa_sponsorship(raw) -> str:
    if raw is None or raw == '':
        return 'unknown'
    v = str(raw).strip().lower()
    if v in ('y', 'true', '1', 'sponsored', 'yes'):
        return 'yes'
    if v in ('n', 'false', '0', 'no'):
        return 'no'
    if v in VISA_VALUES:
        return v
    return 'unknown'


def job_is_featured_active(job: dict, now: str | None = None) -> bool:
    """True when admin/employer featured flag is on and not past featured_until."""
    if not job.get('is_featured'):
        return False
    now = now or datetime.datetime.now().isoformat()
    until = job.get('featured_until')
    if until and str(until) <= now:
        return False
    return True


def featured_order_clause(now_placeholder: str = '?') -> str:
    """SQL fragment: active featured rows sort first."""
    return f"""(
        CASE WHEN is_featured = 1
          AND (featured_until IS NULL OR featured_until > {now_placeholder})
        THEN 1 ELSE 0 END
    ) DESC, created_at DESC"""