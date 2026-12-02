"""Write batch import JSON and review CSV."""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone


def _dated_stem(when: datetime | None = None) -> str:
    when = when or datetime.now(timezone.utc)
    return when.strftime("%Y%m%d")


def write_batch(
    jobs: list[dict],
    output_dir: str,
    meta: dict | None = None,
    when: datetime | None = None,
) -> tuple[str, str]:
    os.makedirs(output_dir, exist_ok=True)
    stem = _dated_stem(when)
    json_path = os.path.join(output_dir, f"batch-{stem}-import.json")
    csv_path = os.path.join(output_dir, f"batch-{stem}-review.csv")

    payload = {
        "generated_at": (when or datetime.now(timezone.utc)).isoformat(),
        "dry_run": True,
        "meta": meta or {},
        "jobs": jobs,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    fields = [
        "title",
        "company",
        "location",
        "close_date",
        "summary",
        "category",
        "apply_url",
        "work_type",
        "work_arrangement",
        "salary",
        "visa_sponsorship",
        "sponsorship_likelihood",
        "onshore_only",
        "sponsorship_quote",
        "industry",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for job in jobs:
            writer.writerow(job)

    return json_path, csv_path