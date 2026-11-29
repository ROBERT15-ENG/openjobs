#!/usr/bin/env python3
"""
Purge resume_text / cv_link for seeker accounts inactive beyond retention.

Default: remove CV data when the user has no login activity signal (updated_at on
applications or account creation) older than CV_RETENTION_DAYS (default 730).

Run via cron on the droplet after counsel confirms retention schedule:

    SQLITE_PATH=/var/lib/openjobs/jobs.db python3 scripts/cleanup_inactive_cv.py --dry-run
"""
import argparse
import os
import sqlite3
import sys

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
from db import resolve_sqlite_path  # noqa: E402

DEFAULT_DAYS = int(os.environ.get('CV_RETENTION_DAYS', '730'))


def main():
    parser = argparse.ArgumentParser(description='Remove stale CV text from inactive accounts')
    parser.add_argument('--db', default=resolve_sqlite_path())
    parser.add_argument('--days', type=int, default=DEFAULT_DAYS)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT u.id, u.email, u.resume_text
        FROM users u
        WHERE u.role = 'user'
          AND (u.resume_text IS NOT NULL AND TRIM(u.resume_text) != '')
          AND NOT EXISTS (
            SELECT 1 FROM applications a
            WHERE a.user_id = u.id
              AND a.applied_at >= datetime('now', ?)
          )
          AND u.created_at < datetime('now', ?)
        """,
        (f'-{args.days} days', f'-{args.days} days'),
    ).fetchall()

    print(f'Found {len(rows)} accounts with CV data inactive > {args.days} days')
    for row in rows:
        print(f"  user {row['id']} {row['email']}")
        if not args.dry_run:
            conn.execute(
                "UPDATE users SET resume_text = NULL, cv_link = NULL, skills = NULL WHERE id = ?",
                (row['id'],),
            )
    if not args.dry_run and rows:
        conn.commit()
    conn.close()
    if args.dry_run:
        print('Dry run — no changes written')


if __name__ == '__main__':
    main()