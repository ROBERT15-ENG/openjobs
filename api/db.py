#!/usr/bin/env python3
"""OpenJobs SQLite configuration — single path and connection helper."""
from __future__ import annotations

import os
import sqlite3
from typing import Optional

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
_DEFAULT_PATH = os.path.join(_REPO_ROOT, 'jobs.db')
_BUSY_TIMEOUT_MS = int(os.environ.get('SQLITE_BUSY_TIMEOUT_MS', '10000'))

_POSTGRES_PREFIXES = ('postgres://', 'postgresql://', 'postgresql+')


def resolve_sqlite_path() -> str:
    """Return absolute path to the SQLite database file.

    Prefers ``SQLITE_PATH``. Falls back to ``DATABASE_URL`` only when it looks
  like a filesystem path (backward compatibility). Raises if a Postgres URL is set.
    """
    raw = (os.environ.get('SQLITE_PATH') or os.environ.get('DATABASE_URL') or '').strip()
    if not raw:
        return _DEFAULT_PATH
    lower = raw.lower()
    for prefix in _POSTGRES_PREFIXES:
        if lower.startswith(prefix):
            raise RuntimeError(
                'OpenJobs uses SQLite only. DATABASE_URL looks like PostgreSQL '
                f'({raw!r}). Set SQLITE_PATH to a file path (e.g. /var/lib/openjobs/jobs.db) instead, '
                'or remove the Postgres DATABASE_URL.'
            )
    return os.path.abspath(os.path.expanduser(raw))


def connect(path: Optional[str] = None, *, check_same_thread: bool = True) -> sqlite3.Connection:
    """Open a SQLite connection with WAL, busy timeout, and foreign keys."""
    db_path = path or resolve_sqlite_path()
    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(
        db_path,
        timeout=_BUSY_TIMEOUT_MS / 1000.0,
        check_same_thread=check_same_thread,
    )
    conn.row_factory = sqlite3.Row
    conn.execute(f'PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}')
    conn.execute('PRAGMA journal_mode = WAL')
    conn.execute('PRAGMA foreign_keys = ON')
    return conn