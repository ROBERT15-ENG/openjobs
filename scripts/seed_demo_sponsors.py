#!/usr/bin/env python3
"""Insert demo sponsors for local screenshots (safe to re-run)."""
import os
import sys

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))

from db import connect, resolve_sqlite_path
from db_schema import init_db

DEMO = [
    {
        "name": "SkyPath Airlines",
        "logo_url": "",
        "link_url": "https://example.com/skypath-careers",
        "tagline": "Cabin crew and engineering roles with employer-sponsored visas.",
        "slot_type": "featured_employer",
        "target_country": "Australia",
        "target_industry": "Aviation",
    },
    {
        "name": "MigrateAU Partners",
        "logo_url": "",
        "link_url": "https://example.com/migrateau",
        "tagline": "Employer-nominated visas for health and tech teams.",
        "slot_type": "search_infeed",
        "target_country": "Australia",
    },
    {
        "name": "Global Talent Co",
        "logo_url": "",
        "link_url": "https://example.com/global-talent",
        "tagline": "Relocation support on selected software roles.",
        "slot_type": "visa_job_banner",
        "target_country": "Australia",
    },
]


def main():
    path = resolve_sqlite_path()
    init_db(path)
    con = connect(path)
    try:
        for row in DEMO:
            exists = con.execute(
                "SELECT id FROM sponsors WHERE name = ? AND slot_type = ?",
                (row["name"], row["slot_type"]),
            ).fetchone()
            if exists:
                continue
            con.execute(
                """
                INSERT INTO sponsors (
                    name, logo_url, link_url, tagline, slot_type,
                    start_date, active, target_country, target_industry,
                    impressions, clicks, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, date('now'), 1, ?, ?, 0, 0,
                          datetime('now'), datetime('now'))
                """,
                (
                    row["name"],
                    row.get("logo_url") or None,
                    row["link_url"],
                    row["tagline"],
                    row["slot_type"],
                    row.get("target_country"),
                    row.get("target_industry"),
                ),
            )
        visa_job = con.execute(
            "SELECT id FROM jobs WHERE description LIKE '%visa sponsorship%' LIMIT 1"
        ).fetchone()
        count = con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        while count < 6:
            con.execute(
                """
                INSERT INTO jobs (
                    title, company, location, description, category,
                    is_active, created_at, work_type, work_arrangement
                ) VALUES (?, ?, 'Melbourne, VIC, Australia', 'Demo filler listing.', 'General',
                          1, datetime('now'), 'full_time', 'remote')
                """,
                (f"Demo Role {count + 1}", f"Company {count + 1}"),
            )
            count += 1

        if not visa_job:
            con.execute(
                """
                INSERT INTO jobs (
                    title, company, location, description, salary, category,
                    is_active, created_at, work_type, work_arrangement,
                    is_featured, is_visa, sponsor_featured, application_count
                ) VALUES (
                    'Senior Backend Engineer',
                    'TechNomad AU',
                    'Sydney, NSW, Australia',
                    'Build visa sponsorship tooling for employers. Visa sponsorship available for the right candidate.',
                    'AUD 150,000 – 180,000',
                    'Engineering',
                    1, datetime('now'), 'full_time', 'hybrid',
                    0, 1, 1, 3
                )
                """
            )
        con.commit()
        print(f"Demo sponsors ready in {path}")
    finally:
        con.close()


if __name__ == "__main__":
    main()