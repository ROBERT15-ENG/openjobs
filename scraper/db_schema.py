"""SQLite jobs table helpers — tolerate main schema without scraper-only columns."""
from __future__ import annotations

import sqlite3


def jobs_table_columns(con: sqlite3.Connection) -> set[str]:
    try:
        rows = con.execute("PRAGMA table_info(jobs)").fetchall()
    except sqlite3.Error:
        return set()
    return {str(row[1]) for row in rows}


def ensure_apply_url_column(con: sqlite3.Connection) -> bool:
    """Add apply_url when missing (idempotent). Returns whether the column exists after call."""
    cols = jobs_table_columns(con)
    if "apply_url" in cols:
        return True
    try:
        con.execute("ALTER TABLE jobs ADD COLUMN apply_url TEXT")
        return True
    except sqlite3.Error:
        return False