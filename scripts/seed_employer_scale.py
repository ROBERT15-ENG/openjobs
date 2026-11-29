#!/usr/bin/env python3
"""Dev-only seed: ~1000 applications across 2–3 jobs for one employer.

Usage:
  SQLITE_PATH=/tmp/scale.db python scripts/seed_employer_scale.py --count 1000
  python scripts/benchmark_employer_scale.py --db /tmp/scale.db
"""
from __future__ import annotations

import argparse
import datetime
import os
import random
import sys

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))
sys.path.insert(0, _ROOT)

from werkzeug.security import generate_password_hash

from application_stages import EMPLOYER_STAGES
from db import connect
from db_schema import init_db

STAGES = EMPLOYER_STAGES


def main() -> None:
    p = argparse.ArgumentParser(description="Seed employer scale test data (dev only)")
    p.add_argument("--db", default=os.environ.get("SQLITE_PATH", "/tmp/openjobs-scale.db"))
    p.add_argument("--count", type=int, default=1000)
    p.add_argument("--employer-email", default="scale.employer@openjobs.dev")
    args = p.parse_args()
    if os.environ.get("FLASK_ENV") == "production":
        raise SystemExit("Refusing to seed in production")
    init_db(args.db)
    con = connect(args.db)
    now = datetime.datetime.now().isoformat()
    pw = generate_password_hash("ScaleTest1!")
    con.execute(
        "INSERT OR IGNORE INTO users (name, email, password_hash, role, email_confirmed, company) "
        "VALUES ('Scale Employer', ?, ?, 'employer', 1, 'ScaleCo')",
        (args.employer_email, pw),
    )
    emp_id = con.execute("SELECT id FROM users WHERE email=?", (args.employer_email,)).fetchone()[0]
    job_ids = []
    for i, title in enumerate(("Platform Engineer", "Support Analyst", "Graduate Program")):
        row = con.execute(
            "SELECT id FROM jobs WHERE employer_id=? AND title=?",
            (emp_id, title),
        ).fetchone()
        if row:
            job_ids.append(row[0])
        else:
            con.execute(
                """INSERT INTO jobs (title, company, location, description, employer_id, is_active, created_at)
                   VALUES (?, 'ScaleCo', 'Sydney', 'Scale test role', ?, 1, ?)""",
                (title, emp_id, now),
            )
            job_ids.append(con.execute("SELECT last_insert_rowid()").fetchone()[0])
    primary = job_ids[0]
    con.execute(
        """INSERT OR REPLACE INTO job_screening_questions
           (id, job_id, sort_order, prompt, kind, choices, created_at)
           VALUES (NULL, ?, 0, 'Do you have working rights in Australia?', 'yes_no', '["yes","no"]', ?)""",
        (primary, now),
    )
    qid = con.execute(
        "SELECT id FROM job_screening_questions WHERE job_id=?",
        (primary,),
    ).fetchone()[0]
    existing = con.execute(
        "SELECT COUNT(*) FROM applications WHERE job_id IN ({})".format(
            ",".join("?" * len(job_ids))
        ),
        job_ids,
    ).fetchone()[0]
    to_create = max(0, args.count - existing)
    print(f"DB={args.db} employer={args.employer_email} existing={existing} adding={to_create}")
    random.seed(42)
    locations = ["Sydney", "Melbourne", "Nairobi", "Remote"]
    visa_vals = ["citizen", "needs_sponsorship", "permanent", "work visa"]
    batch = 200
    created = 0
    while created < to_create:
        n = min(batch, to_create - created)
        for j in range(n):
            idx = created + j
            job_id = primary if idx < int(to_create * 0.85) else random.choice(job_ids[1:])
            email = f"scale.seeker.{idx}@openjobs.dev"
            con.execute(
                "INSERT OR IGNORE INTO users (name, email, password_hash, role, email_confirmed, "
                "preferred_location, visa_status) VALUES (?, ?, 'x', 'user', 1, ?, ?)",
                (f"Seeker {idx}", email, random.choice(locations), random.choice(visa_vals)),
            )
            uid = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]
            if con.execute(
                "SELECT id FROM applications WHERE job_id=? AND user_id=?",
                (job_id, uid),
            ).fetchone():
                continue
            st = STAGES[idx % len(STAGES)]
            con.execute(
                """INSERT INTO applications (job_id, user_id, status, applied_at, employer_rating)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    job_id,
                    uid,
                    st,
                    (datetime.datetime.now() - datetime.timedelta(hours=idx)).isoformat(),
                    (idx % 5) + 1 if idx % 4 == 0 else None,
                ),
            )
            app_id = con.execute("SELECT last_insert_rowid()").fetchone()[0]
            ans = "yes" if idx % 3 else "no"
            con.execute(
                "INSERT OR IGNORE INTO application_screening_answers "
                "(application_id, question_id, answer, created_at) VALUES (?, ?, ?, ?)",
                (app_id, qid, ans, now),
            )
        con.commit()
        created += n
        print(f"  … {created}/{to_create}")
    for jid in job_ids:
        con.execute(
            "UPDATE jobs SET application_count = (SELECT COUNT(*) FROM applications WHERE job_id=?) WHERE id=?",
            (jid, jid),
        )
    con.commit()
    con.close()
    print("Done.")


if __name__ == "__main__":
    main()