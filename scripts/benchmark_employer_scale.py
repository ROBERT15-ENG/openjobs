#!/usr/bin/env python3
"""Measure employer API timings (dev). Run seed first."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))
sys.path.insert(0, _ROOT)

import jwt

from db_schema import init_db

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("SECRET_KEY", "test-secret")

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", required=True)
    p.add_argument("--employer-email", default="scale.employer@openjobs.dev")
    p.add_argument("--drop-scale-indexes", action="store_true", help="Simulate pre-index baseline")
    args = p.parse_args()
    os.environ["SQLITE_PATH"] = args.db
    init_db(args.db)
    import sqlite3

    if args.drop_scale_indexes:
        con = sqlite3.connect(args.db)
        for name in (
            "idx_applications_job_status",
            "idx_applications_job_applied",
            "idx_applications_applied",
            "idx_jobs_employer_active",
            "idx_screening_ans_q",
        ):
            con.execute(f"DROP INDEX IF EXISTS {name}")
        con.commit()
        con.close()
        label = "before_indexes"
    else:
        label = "after_indexes"

    import server as server_mod

    server_mod.DB_PATH = args.db
    client = server_mod.app.test_client()
    import sqlite3 as sq

    con = sq.connect(args.db)
    emp_id = con.execute(
        "SELECT id FROM users WHERE email=?",
        (args.employer_email,),
    ).fetchone()[0]
    con.close()
    token = jwt.encode(
        {
            "user_id": emp_id,
            "email": args.employer_email,
            "role": "employer",
            "employer_id": emp_id,
        },
        server_mod.JWT_SECRET,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}

    def lap(name, fn):
        t0 = time.perf_counter()
        fn()
        ms = (time.perf_counter() - t0) * 1000
        return {name: round(ms, 2)}

    job_id = client.get("/api/employer/applications", headers=headers).get_json()["jobs"][0]["id"]
    results = {}
    results.update(
        lap(
            "list_page_25",
            lambda: client.get(
                f"/api/employer/applications?job_id={job_id}&limit=25&page=1&q=Seeker",
                headers=headers,
            ),
        )
    )
    results.update(
        lap(
            "stage_counts",
            lambda: client.get(
                f"/api/employer/applications?job_id={job_id}&limit=1",
                headers=headers,
            ),
        )
    )
    results.update(
        lap(
            "kanban_page",
            lambda: client.get(f"/api/kanban/{job_id}?limit=25", headers=headers),
        )
    )
    ids = client.get(
        f"/api/employer/applications?job_id={job_id}&limit=100",
        headers=headers,
    ).get_json()["applications"][:50]
    id_list = [a["id"] for a in ids]
    results.update(
        lap(
            "bulk_status_50",
            lambda: client.post(
                "/api/employer/applications/bulk-status",
                headers=headers,
                json={"application_ids": id_list, "status": "reviewing"},
            ),
        )
    )
    out = {"label": label, "db": args.db, "timings_ms": results}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()