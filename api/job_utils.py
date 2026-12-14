"""Shared job helpers — external apply URLs and public location display."""
import json
import re

from scraper.visa_rubric import rewrite_sponsorship_likelihood_text

_EMPLOYER_APPLY_LINE = re.compile(
    r"^Apply on the employer site:\s*(https?://\S+)\s*$",
    re.IGNORECASE,
)

_STREET_SEGMENT = re.compile(
    r"^\d+\s|[#]\s*\d|"
    r"\b(street|st\.?|road|rd\.?|avenue|ave\.?|boulevard|blvd\.?|drive|dr\.?|"
    r"lane|ln\.?|crescent|cres\.?|court|ct\.?|way|highway|hwy\.?|parade|pde\.?)\b",
    re.IGNORECASE,
)


def validate_apply_url(raw) -> str | None:
    """Return a normalised http(s) apply_url or None. Raises ValueError if invalid."""
    if raw is None or raw == "":
        return None
    url = str(raw).strip()
    if not url:
        return None
    if len(url) > 2048:
        raise ValueError("apply_url too long (max 2048)")
    lower = url.lower()
    if not (lower.startswith("http://") or lower.startswith("https://")):
        raise ValueError("apply_url must start with http:// or https://")
    return url


def apply_url_from_description(description: str | None) -> str | None:
    """Parse trailing 'Apply on the employer site: <url>' line (description unchanged)."""
    if not description:
        return None
    lines = description.rstrip().split("\n")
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
        url = apply_url_from_description(row["description"])
        if url:
            con.execute("UPDATE jobs SET apply_url = ? WHERE id = ?", (url, row["id"]))
            updated += 1
    return updated


def _looks_like_street(segment: str) -> bool:
    return bool(_STREET_SEGMENT.search(segment.strip()))


def public_job_location(location: str | None) -> str | None:
    """City, state/region, and country only — never a street address."""
    if location is None:
        return None
    raw = location.strip()
    if not raw:
        return location
    lower = raw.lower()
    if lower in ("remote", "work from home", "wfh") or "remote" in lower and "," not in raw:
        return raw
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    while parts and _looks_like_street(parts[0]):
        parts.pop(0)
    if not parts:
        return raw
    return ", ".join(parts)


def _onshore_from_search_summary(raw: str | None) -> bool:
    if not raw:
        return False
    try:
        meta = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return False
    return bool(meta.get("onshore_only")) if isinstance(meta, dict) else False


def public_job_row(row: dict) -> dict:
    """Public API shape: safe location + normalised apply_url."""
    out = dict(row)
    if desc := out.get("description"):
        onshore = _onshore_from_search_summary(out.get("search_summary"))
        out["description"] = rewrite_sponsorship_likelihood_text(
            str(desc), onshore_only=onshore
        )
    if "search_summary" in out:
        del out["search_summary"]
    if "sponsorship_likelihood" in out:
        del out["sponsorship_likelihood"]
    if "location" in out:
        out["location"] = public_job_location(out.get("location"))
    url = out.get("apply_url")
    if url is not None:
        trimmed = str(url).strip()
        out["apply_url"] = trimmed if trimmed else None
    return out