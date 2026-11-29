"""Shared job helpers — featured window, visa sponsorship, external apply URLs."""
import datetime
import re

VISA_VALUES = frozenset({'yes', 'no', 'unknown'})
_EMPLOYER_APPLY_LINE = re.compile(
    r'^Apply on the employer site:\s*(https?://\S+)\s*$',
    re.IGNORECASE,
)


def validate_apply_url(raw) -> str | None:
    """Return a normalised http(s) apply_url or None. Raises ValueError if invalid."""
    if raw is None or raw == '':
        return None
    url = str(raw).strip()
    if not url:
        return None
    if len(url) > 2048:
        raise ValueError('apply_url too long (max 2048)')
    lower = url.lower()
    if not (lower.startswith('http://') or lower.startswith('https://')):
        raise ValueError('apply_url must start with http:// or https://')
    return url


def apply_url_from_description(description: str | None) -> str | None:
    """Parse trailing 'Apply on the employer site: <url>' line (description unchanged)."""
    if not description:
        return None
    lines = description.rstrip().split('\n')
    for line in reversed(lines):
        stripped = line.strip()
        if not stripped:
            continue
        match = _EMPLOYER_APPLY_LINE.match(stripped)
        if match:
            try:
                return validate_apply_url(match.group(1))
            except ValueError:
                return None
        break
    return None


def backfill_apply_urls(con) -> int:
    """Set apply_url from description footer where missing. Idempotent."""
    rows = con.execute(
        "SELECT id, description FROM jobs WHERE apply_url IS NULL OR trim(apply_url) = ''"
    ).fetchall()
    updated = 0
    for row in rows:
        url = apply_url_from_description(row['description'])
        if url:
            con.execute('UPDATE jobs SET apply_url = ? WHERE id = ?', (url, row['id']))
            updated += 1
    return updated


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