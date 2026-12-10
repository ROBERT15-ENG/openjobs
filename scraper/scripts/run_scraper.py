#!/usr/bin/env python3
"""Daily visa sponsorship scraper — dry run by default."""
from __future__ import annotations

import argparse
import os
import sys

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scraper.config_loader import load_employers
from scraper.import_db import import_batch_file
from scraper.output import write_batch
from scraper.pipeline import run_scrape


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OpenJobs visa careers scraper")
    parser.add_argument(
        "--output-dir",
        default=os.environ.get("SCRAPER_OUTPUT_DIR", os.path.join(_REPO_ROOT, "scraper_output")),
        help="Directory for batch JSON/CSV (default: ./scraper_output)",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to employers YAML (default: scraper/config/employers.yaml)",
    )
    parser.add_argument(
        "--employers",
        default=None,
        help="Comma-separated employer ids to run (default: all enabled)",
    )
    parser.add_argument(
        "--limit-per-employer",
        type=int,
        default=int(os.environ.get("SCRAPER_PER_EMPLOYER_LIMIT", "30")),
    )
    parser.add_argument(
        "--db",
        default=os.environ.get("DATABASE_URL", os.path.join(_REPO_ROOT, "jobs.db")),
        help="SQLite path for dedupe (read-only unless --import)",
    )
    parser.add_argument(
        "--import",
        dest="import_file",
        metavar="FILE",
        default=None,
        help="Import an approved batch-YYYYMMDD-import.json into the database",
    )
    parser.add_argument(
        "--auto-import",
        action="store_true",
        help="After a successful scrape, import the batch JSON into the database (for cron)",
    )
    args = parser.parse_args(argv)

    if args.import_file:
        result = import_batch_file(args.db, args.import_file)
        print(f"Import complete: {result}")
        return 0

    employers = load_employers(args.config)
    if args.employers:
        wanted = {x.strip() for x in args.employers.split(",") if x.strip()}
        employers = [e for e in employers if e.get("id") in wanted]

    db_for_dedupe = args.db if os.path.isfile(args.db) else None
    jobs, meta = run_scrape(
        employers,
        per_employer_limit=args.limit_per_employer,
        db_path=db_for_dedupe,
    )
    json_path, csv_path = write_batch(jobs, args.output_dir, meta=meta)
    print(f"Dry run complete — {len(jobs)} jobs")
    print(f"  JSON: {json_path}")
    print(f"  CSV:  {csv_path}")
    if args.auto_import:
        if not os.path.isfile(args.db):
            print(f"Auto-import skipped: database not found at {args.db}")
        else:
            result = import_batch_file(args.db, json_path)
            print(f"Auto-import complete: {result}")
    if meta.get("errors"):
        print("Errors:")
        for err in meta["errors"]:
            print(f"  - {err}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())