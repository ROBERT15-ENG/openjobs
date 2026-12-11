#!/usr/bin/env python3
"""Send daily/weekly search alert digests. Run from cron (see docs/deploy/)."""
from __future__ import annotations

import datetime
import os
import sys

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, 'api'))

from dotenv import load_dotenv

load_dotenv(os.path.join(_ROOT, '.env'))

from db import connect, resolve_sqlite_path  # noqa: E402
from db_schema import init_db  # noqa: E402
from job_alert_matching import filter_jobs_for_alert  # noqa: E402
from email_notifier import send_search_alert_digest, is_configured, APP_URL  # noqa: E402


def _eligible_frequency(freq: str, utc_now: datetime.datetime) -> bool:
    if freq == 'daily':
        return True
    if freq == 'weekly':
        return utc_now.weekday() == 0  # Monday UTC
    return False


def main() -> int:
    db_path = resolve_sqlite_path()
    init_db(db_path)
    con = connect(db_path)
    now = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now.replace(tzinfo=None).isoformat()

    alerts = con.execute(
        "SELECT * FROM search_alerts WHERE status = 'active'"
    ).fetchall()

    if not is_configured():
        print('[send_search_alerts] SMTP not configured — exiting')
        return 0

    listable = con.execute(
        """SELECT * FROM jobs WHERE is_active = 1
           AND (expires_at IS NULL OR expires_at > ?)""",
        (now_iso,),
    ).fetchall()
    jobs = [dict(j) for j in listable]

    sent = 0
    for alert in alerts:
        alert = dict(alert)
        if not _eligible_frequency(alert.get('frequency') or 'weekly', now):
            continue
        since = alert.get('last_sent_at') or alert.get('confirmed_at') or alert.get('created_at')
        fresh = [
            j for j in jobs
            if (j.get('created_at') or '') > (since or '')
        ]
        matched = filter_jobs_for_alert(alert, fresh)
        if not matched:
            continue
        unsub = f"{APP_URL}/api/search-alerts/unsubscribe?token={alert['unsubscribe_token']}"
        kw = alert.get('keywords') or alert.get('category') or 'your search'
        result = send_search_alert_digest(alert['email'], matched, unsub, kw)
        if result.get('success'):
            con.execute(
                "UPDATE search_alerts SET last_sent_at = ? WHERE id = ?",
                (now_iso, alert['id']),
            )
            sent += 1
        else:
            print(f"[send_search_alerts] failed id={alert['id']}: {result.get('error')}")

    con.commit()
    con.close()
    print(f"[send_search_alerts] sent {sent} digests")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())