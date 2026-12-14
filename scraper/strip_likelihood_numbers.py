#!/usr/bin/env python3
"""Rewrite stored job descriptions: numeric sponsorship likelihood → plain-words labels."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scraper.visa_rubric import rewrite_sponsorship_likelihood_text  # noqa: E402

_OLD_DISCLAIMER_SNIPPET = (
    "The sponsorship likelihood is our estimate based only on the wording of the employer's ad."
)
_NEW_DISCLAIMER_SNIPPET = (
    "The sponsorship label reflects our reading of the employer's ad wording only."
)


def _meta_from_row(row: sqlite3.Row) -> dict:
    raw = row["search_summary"] if "search_summary" in row.keys() else None
    if not raw:
        return {}
    try:
        meta = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}
    return meta if isinstance(meta, dict) else {}


def _needs_rewrite(description: str) -> bool:
    lower = description or ""
    return (
        "Sponsorship likelihood:" in lower
        or "sponsorship likelihood score" in lower
        or _OLD_DISCLAIMER_SNIPPET in description
    )


def strip_db(db_path: str, *, apply: bool) -> dict:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    cols = {r[1] for r in con.execute("PRAGMA table_info(jobs)").fetchall()}
    if "description" not in cols:
        con.close()
        return {"error": "jobs.description column missing", "updated": 0, "candidates": 0}

    select = "SELECT id, description"
    if "search_summary" in cols:
        select += ", search_summary"
    rows = con.execute(f"{select} FROM jobs").fetchall()

    candidates = 0
    updated = 0
    for row in rows:
        desc = row["description"] or ""
        if not _needs_rewrite(desc):
            continue
        candidates += 1
        meta = _meta_from_row(row)
        onshore = bool(meta.get("onshore_only"))
        new_desc = rewrite_sponsorship_likelihood_text(desc, onshore_only=onshore)
        if _OLD_DISCLAIMER_SNIPPET in new_desc:
            new_desc = new_desc.replace(_OLD_DISCLAIMER_SNIPPET, _NEW_DISCLAIMER_SNIPPET)
        if new_desc == desc:
            continue
        updated += 1
        if apply:
            con.execute("UPDATE jobs SET description = ? WHERE id = ?", (new_desc, row["id"]))

    if apply:
        con.commit()
    con.close()
    return {"candidates": candidates, "updated": updated, "dry_run": not apply}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "database",
        nargs="?",
        default=os.environ.get("DATABASE_URL", os.path.join(_REPO_ROOT, "jobs.db")),
        help="Path to SQLite jobs database (default: DATABASE_URL or jobs.db)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write changes (default: dry-run counts only)",
    )
    args = parser.parse_args()
    result = strip_db(args.database, apply=args.apply)
    if result.get("error"):
        print(result["error"], file=sys.stderr)
        sys.exit(1)
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(
        f"[{mode}] candidates={result['candidates']} descriptions_with_legacy_scores, "
        f"would_update={result['updated']}"
    )
    if not args.apply and result["updated"]:
        print("Re-run with --apply to persist changes.")


if __name__ == "__main__":
    main()