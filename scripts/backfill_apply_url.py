#!/usr/bin/env python3
"""Backfill jobs.apply_url from description footer lines (idempotent)."""
import os
import sys

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
sys.path.insert(0, _ROOT)

from db import connect, resolve_sqlite_path  # noqa: E402
from db_schema import init_db  # noqa: E402
from job_utils import backfill_apply_urls  # noqa: E402


def main() -> int:
    path = resolve_sqlite_path()
    init_db(path)
    con = connect(path)
    try:
        n = backfill_apply_urls(con)
        con.commit()
        print(f'Updated apply_url on {n} job(s)')
    finally:
        con.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())