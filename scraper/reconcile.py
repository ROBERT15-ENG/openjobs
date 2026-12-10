"""Re-check imported listings and unpublish closed, stale, or denied URLs."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from scraper.closing_date import parse_closing_date
from scraper.constants import USER_AGENT
from scraper.denylist import is_denied, load_denylist
from scraper.http_client import PoliteHttpClient
from scraper.db_schema import jobs_table_columns
from scraper.robots import RobotsCache

_APPLY_LINE_PREFIX = "Apply on the employer site: "


def reconcile_imported_jobs(
    db_path: str,
    *,
    client: PoliteHttpClient | None = None,
    denylist_path: str | None = None,
) -> dict[str, int]:
    """Deactivate jobs that are denied, closed, or no longer reachable."""
    client = client or PoliteHttpClient()
    robots = RobotsCache(client)
    denylist = load_denylist(denylist_path)
    stats = {"checked": 0, "deactivated": 0, "skipped_robots_closed": 0}

    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    table = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'"
    ).fetchone()
    if not table:
        con.close()
        return {"checked": 0, "deactivated": 0, "skipped_no_table": 1}

    cols = jobs_table_columns(con)
    has_apply_url = "apply_url" in cols
    if has_apply_url:
        rows = con.execute(
            """SELECT id, title, company, apply_url, description, expires_at, is_active, search_summary
               FROM jobs WHERE is_active = 1 AND apply_url IS NOT NULL AND trim(apply_url) != ''"""
        ).fetchall()
    else:
        rows = con.execute(
            """SELECT id, title, company, description, expires_at, is_active, search_summary
               FROM jobs WHERE is_active = 1"""
        ).fetchall()

    now = datetime.now(timezone.utc)
    for row in rows:
        meta_raw = row["search_summary"] or ""
        if "import_source" not in meta_raw and "visa_scraper" not in meta_raw:
            continue
        stats["checked"] += 1
        apply_url = row["apply_url"] if has_apply_url else _apply_url_from_description(row["description"] or "")
        if not apply_url:
            continue
        job = {
            "title": row["title"],
            "company": row["company"],
            "apply_url": apply_url,
            "employer_id": _employer_id_from_meta(meta_raw),
        }
        if is_denied(job, denylist):
            _deactivate(con, row["id"])
            stats["deactivated"] += 1
            continue

        close = parse_closing_date(row["description"] or "", row["expires_at"])
        if close and close < now:
            _deactivate(con, row["id"])
            stats["deactivated"] += 1
            continue

        url = apply_url
        careers = f"{_origin(url)}/"
        if not robots.can_fetch(careers, url, USER_AGENT):
            if robots.host_status(careers) == "closed":
                stats["skipped_robots_closed"] += 1
            continue
        try:
            resp = client.get(url, allow_redirects=True)
            if resp.status_code in (404, 410):
                _deactivate(con, row["id"])
                stats["deactivated"] += 1
        except Exception:
            pass

    con.commit()
    con.close()
    return stats


def _deactivate(con: sqlite3.Connection, job_id: int) -> None:
    con.execute("UPDATE jobs SET is_active = 0 WHERE id = ?", (job_id,))


def _origin(url: str) -> str:
    from urllib.parse import urlparse

    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def _apply_url_from_description(description: str) -> str | None:
    for line in description.splitlines():
        line = line.strip()
        if line.startswith(_APPLY_LINE_PREFIX):
            url = line[len(_APPLY_LINE_PREFIX) :].strip()
            return url or None
    return None


def _employer_id_from_meta(meta_raw: str) -> str:
    try:
        data = json.loads(meta_raw)
        return str(data.get("employer_id") or "")
    except json.JSONDecodeError:
        return ""