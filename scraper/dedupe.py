"""Dedupe scraped jobs against each other and the SQLite jobs table."""
from __future__ import annotations

import sqlite3
from typing import Iterable

from scraper.db_schema import jobs_table_columns


def job_key(title: str, company: str, apply_url: str | None) -> tuple[str, str]:
    t = (title or "").strip().lower()
    c = (company or "").strip().lower()
    if apply_url:
        return ("url", apply_url.strip().lower())
    return ("tc", f"{t}|{c}")


def dedupe_in_memory(jobs: list[dict]) -> list[dict]:
    seen: set[tuple[str, str]] = set()
    out: list[dict] = []
    for j in jobs:
        k = job_key(j.get("title", ""), j.get("company", ""), j.get("apply_url"))
        if k in seen:
            continue
        seen.add(k)
        out.append(j)
    return out


def load_existing_keys(db_path: str) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    try:
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        cols = jobs_table_columns(con)
        if "apply_url" in cols:
            rows = con.execute(
                "SELECT title, company, apply_url FROM jobs WHERE is_active = 1 OR is_active IS NULL"
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT title, company FROM jobs WHERE is_active = 1 OR is_active IS NULL"
            ).fetchall()
        for row in rows:
            apply_url = row["apply_url"] if "apply_url" in cols else None
            keys.add(job_key(row["title"], row["company"], apply_url))
        con.close()
    except sqlite3.Error:
        pass
    return keys


def filter_existing(jobs: Iterable[dict], existing: set[tuple[str, str]]) -> list[dict]:
    out: list[dict] = []
    for j in jobs:
        k = job_key(j.get("title", ""), j.get("company", ""), j.get("apply_url"))
        if k in existing:
            continue
        out.append(j)
    return out