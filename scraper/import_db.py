"""Import an approved batch JSON into SQLite (never auto-posted)."""
from __future__ import annotations

import datetime
import json
import os
import sqlite3

from werkzeug.security import generate_password_hash

from scraper.constants import IMPORT_EMPLOYER_COMPANY, IMPORT_EMPLOYER_EMAIL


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


def import_batch_file(db_path: str, batch_path: str) -> dict:
    with open(batch_path, encoding="utf-8") as f:
        data = json.load(f)

    jobs = data.get("jobs") or []
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    employer_id = _ensure_import_employer(con)
    inserted = 0
    skipped = 0

    for job in jobs:
        title = job.get("title")
        company = job.get("company") or IMPORT_EMPLOYER_COMPANY
        if not title:
            skipped += 1
            continue
        existing = None
        apply_url = job.get("apply_url")
        if apply_url:
            existing = con.execute(
                "SELECT id FROM jobs WHERE apply_url = ?", (apply_url,)
            ).fetchone()
        if not existing:
            existing = con.execute(
                "SELECT id FROM jobs WHERE lower(title) = lower(?) AND lower(company) = lower(?)",
                (title, company),
            ).fetchone()
        if existing:
            skipped += 1
            continue

        meta = {
            "visa_sponsorship": job.get("visa_sponsorship"),
            "sponsorship_likelihood": job.get("sponsorship_likelihood"),
            "onshore_only": job.get("onshore_only"),
            "sponsorship_quote": job.get("sponsorship_quote"),
            "import_source": "visa_scraper",
        }
        expires = (datetime.datetime.utcnow() + datetime.timedelta(days=30)).isoformat()
        con.execute(
            """INSERT INTO jobs (
                title, company, location, description, salary, category, is_active, created_at,
                work_type, work_arrangement, salary_min, salary_max, salary_currency,
                search_summary, selling_points, video_url, expires_at, skills, employer_id,
                company_rating, is_featured, apply_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                title,
                company,
                job.get("location"),
                job.get("description"),
                "",
                job.get("category", "General"),
                1,
                datetime.datetime.utcnow().isoformat(),
                "full_time",
                "onsite",
                None,
                None,
                "AUD",
                json.dumps(meta)[:300],
                "[]",
                "",
                expires,
                "",
                employer_id,
                0,
                0,
                apply_url,
            ),
        )
        inserted += 1

    con.commit()
    con.close()
    return {"inserted": inserted, "skipped": skipped, "employer_id": employer_id}