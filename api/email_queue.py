"""Throttled outbound email queue for bulk stage moves."""
from __future__ import annotations

import datetime
import json
import os
import sqlite3
import threading
import time

THROTTLE_SEC = float(os.environ.get("EMAIL_QUEUE_THROTTLE_SEC", "0.35"))
BATCH_SIZE = int(os.environ.get("EMAIL_QUEUE_BATCH_SIZE", "8"))

_lock = threading.Lock()
_started = False


def enqueue_stage_email(db, application_id: int, new_status: str) -> None:
    now = datetime.datetime.now().isoformat()
    db.execute(
        """INSERT INTO email_queue (application_id, kind, payload_json, status, created_at)
           VALUES (?, ?, ?, 'pending', ?)""",
        (application_id, new_status, json.dumps({"status": new_status}), now),
    )


def _process_one(con: sqlite3.Connection, row) -> None:
    import email_notifier

    qid = row["id"]
    app_id = row["application_id"]
    kind = row["kind"]
    detail = con.execute(
        """SELECT u.email, u.name, j.title, j.company, eu.name AS employer_name
           FROM applications a
           JOIN users u ON u.id = a.user_id
           JOIN jobs j ON j.id = a.job_id
           LEFT JOIN users eu ON eu.id = j.employer_id
           WHERE a.id = ?""",
        (app_id,),
    ).fetchone()
    now = datetime.datetime.now().isoformat()
    if not detail or not detail["email"]:
        con.execute(
            "UPDATE email_queue SET status='failed', sent_at=?, last_error=? WHERE id=?",
            (now, "no email", qid),
        )
        return
    try:
        if kind == "rejected":
            email_notifier.send_rejection_email(
                detail["email"],
                detail["name"] or "Applicant",
                detail["title"],
                detail["company"],
            )
        elif kind == "interview":
            email_notifier.send_interview_email(
                detail["email"],
                detail["name"] or "Applicant",
                detail["title"],
                detail["company"],
                employer_name=detail["employer_name"],
            )
        con.execute(
            "UPDATE email_queue SET status='sent', sent_at=? WHERE id=?",
            (now, qid),
        )
    except Exception as e:
        con.execute(
            "UPDATE email_queue SET status='failed', sent_at=?, last_error=? WHERE id=?",
            (now, str(e)[:500], qid),
        )


def drain_queue(sqlite_path: str, *, max_items: int = BATCH_SIZE) -> int:
    con = sqlite3.connect(sqlite_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=30000")
    rows = con.execute(
        "SELECT id, application_id, kind FROM email_queue WHERE status='pending' "
        "ORDER BY id LIMIT ?",
        (max_items,),
    ).fetchall()
    for row in rows:
        _process_one(con, row)
        con.commit()
        time.sleep(THROTTLE_SEC)
    con.close()
    return len(rows)


def ensure_worker(sqlite_path: str) -> None:
    global _started
    with _lock:
        if _started:
            return
        _started = True

        def _loop():
            while True:
                try:
                    n = drain_queue(sqlite_path, max_items=BATCH_SIZE)
                    if n == 0:
                        time.sleep(2.0)
                except Exception as e:
                    print(f"[email_queue] worker error: {e}")
                    time.sleep(5.0)

        t = threading.Thread(target=_loop, name="email-queue", daemon=True)
        t.start()