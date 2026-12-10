"""Import an approved batch JSON into SQLite (never auto-posted unless --auto-import)."""
from __future__ import annotations

import datetime
import json
import os
import sqlite3

from werkzeug.security import generate_password_hash

from scraper.closing_date import parse_closing_date
from scraper.constants import IMPORT_EMPLOYER_COMPANY, IMPORT_EMPLOYER_EMAIL
from scraper.db_schema import ensure_apply_url_column, jobs_table_columns


def _ensure_import_employer(con: sqlite3.Connection) -> int:
    row = con.execute(
        "SELECT id FROM users WHERE email = ? AND role = 'employer'",
        (IMPORT_EMPLOYER_EMAIL,),
    ).fetchone()
    if row:
        return int(row[0])

    pwd = generate_password_hash(os.urandom(16).hex())
    con.execute(
        """INSERT INTO users (name, email, password_hash, role, created_at)
           VALUES (?, ?, ?, 'employer', ?)""",
        (
            IMPORT_EMPLOYER_COMPANY,
            IMPORT_EMPLOYER_EMAIL,
            pwd,
            datetime.datetime.utcnow().isoformat(),
        ),
    )
    return int(con.execute("SELECT last_insert_rowid()").fetchone()[0])


def _expires_at(job: dict) -> str:
    close = job.get("close_date")
    if close:
        return str(close)
    parsed = parse_closing_date(job.get("description") or "", close)
    if parsed:
        return parsed.isoformat()
    return (datetime.datetime.utcnow() + datetime.timedelta(days=30)).isoformat()


def _find_existing(con: sqlite3.Connection, title: str, company: str, apply_url: str | None, cols: set[str]):
    if apply_url and "apply_url" in cols:
        row = con.execute(
            "SELECT id FROM jobs WHERE apply_url = ?", (apply_url,)
        ).fetchone()
        if row:
            return row
    return con.execute(
        "SELECT id FROM jobs WHERE lower(title) = lower(?) AND lower(company) = lower(?)",
        (title, company),
    ).fetchone()


def import_batch_file(db_path: str, batch_path: str) -> dict:
    with open(batch_path, encoding="utf-8") as f:
        data = json.load(f)

    jobs = data.get("jobs") or []
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    if not jobs_table_columns(con):
        con.close()
        return {"inserted": 0, "skipped": len(jobs), "error": "jobs table missing"}

    ensure_apply_url_column(con)
    cols = jobs_table_columns(con)
    has_apply_url = "apply_url" in cols
    employer_id = _ensure_import_employer(con)
    inserted = 0
    skipped = 0

    for job in jobs:
        title = job.get("title")
        company = job.get("company") or IMPORT_EMPLOYER_COMPANY
        if not title:
            skipped += 1
            continue
        apply_url = job.get("apply_url")
        if _find_existing(con, title, company, apply_url, cols):
            skipped += 1
            continue

        meta = {
            "visa_sponsorship": job.get("visa_sponsorship"),
            "sponsorship_likelihood": job.get("sponsorship_likelihood"),
            "onshore_only": job.get("onshore_only"),
            "sponsorship_quote": job.get("sponsorship_quote"),
            "import_source": "visa_scraper",
            "employer_id": job.get("employer_id"),
            "close_date": job.get("close_date"),
        }
        if apply_url and not has_apply_url:
            meta["apply_url"] = apply_url
        work_type = (job.get("work_type") or "").strip() or None
        work_arrangement = (job.get("work_arrangement") or "").strip() or None
        salary_display = (job.get("salary") or "").strip()

        base_values = {
            "title": title,
            "company": company,
            "location": job.get("location"),
            "description": job.get("description"),
            "salary": salary_display,
            "category": job.get("category", "General"),
            "is_active": 1,
            "created_at": datetime.datetime.utcnow().isoformat(),
            "work_type": work_type,
            "work_arrangement": work_arrangement,
            "salary_min": None,
            "salary_max": None,
            "salary_currency": "AUD" if salary_display else None,
            "search_summary": json.dumps(meta)[:500],
            "selling_points": "[]",
            "video_url": "",
            "expires_at": _expires_at(job),
            "skills": "",
            "employer_id": employer_id,
            "company_rating": 0,
            "is_featured": 0,
        }
        if has_apply_url:
            base_values["apply_url"] = apply_url

        columns = [c for c in base_values if c in cols]
        if not columns:
            skipped += 1
            continue
        placeholders = ", ".join("?" for _ in columns)
        col_sql = ", ".join(columns)
        con.execute(
            f"INSERT INTO jobs ({col_sql}) VALUES ({placeholders})",
            tuple(base_values[c] for c in columns),
        )
        inserted += 1

    con.commit()
    con.close()
    return {"inserted": inserted, "skipped": skipped, "employer_id": employer_id}