"""apply_url validation, description parsing, and JSON-LD directApply."""
import os
import sys
import tempfile
import unittest
import sqlite3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from job_utils import (  # noqa: E402
    apply_url_from_description,
    backfill_apply_urls,
    public_job_location,
    public_job_row,
    validate_apply_url,
)
from seo_utils import job_posting_schema_dict  # noqa: E402


class ApplyUrlValidationTests(unittest.TestCase):
    def test_http_https_only(self):
        self.assertEqual(validate_apply_url("https://x.com/a"), "https://x.com/a")
        with self.assertRaises(ValueError):
            validate_apply_url("ftp://x.com")

    def test_parse_description_footer(self):
        desc = "Great role.\n\nApply on the employer site: https://co.example/job/9"
        self.assertEqual(
            apply_url_from_description(desc),
            "https://co.example/job/9",
        )


class PublicLocationTests(unittest.TestCase):
    def test_strips_street_segment(self):
        raw = "42 George Street, Sydney, NSW, Australia"
        self.assertEqual(public_job_location(raw), "Sydney, NSW, Australia")

    def test_api_row_normalises_location(self):
        row = {
            "id": 1,
            "location": "99 King Rd, Brisbane, QLD",
            "apply_url": " https://employer.example/x ",
        }
        out = public_job_row(row)
        self.assertEqual(out["location"], "Brisbane, QLD")
        self.assertEqual(out["apply_url"], "https://employer.example/x")


class BackfillTests(unittest.TestCase):
    def test_backfill_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.db")
            con = sqlite3.connect(path)
            con.row_factory = sqlite3.Row
            con.execute(
                """CREATE TABLE jobs (
                    id INTEGER PRIMARY KEY,
                    title TEXT,
                    company TEXT,
                    description TEXT,
                    apply_url TEXT
                )"""
            )
            con.execute(
                """INSERT INTO jobs (title, company, description)
                   VALUES (?, ?, ?)""",
                (
                    "Scraped",
                    "Co",
                    "Summary\nApply on the employer site: https://employer.test/apply",
                ),
            )
            con.commit()
            n1 = backfill_apply_urls(con)
            con.commit()
            n2 = backfill_apply_urls(con)
            self.assertEqual(n1, 1)
            self.assertEqual(n2, 0)
            url = con.execute("SELECT apply_url FROM jobs").fetchone()[0]
            self.assertEqual(url, "https://employer.test/apply")
            con.close()


class JsonLdDirectApplyTests(unittest.TestCase):
    def test_v1_external_only_direct_apply_false(self):
        os.environ["ENABLE_IN_APP_APPLY"] = "false"
        job = {
            "id": 2,
            "title": "T",
            "company": "C",
            "description": "d",
            "created_at": "2026-01-01",
        }
        schema = job_posting_schema_dict(job, "https://openjobs.com.au/jobs/2")
        self.assertFalse(schema["directApply"])

    def test_external_direct_apply_false(self):
        job = {
            "id": 1,
            "title": "T",
            "company": "C",
            "description": "d",
            "created_at": "2026-01-01",
            "apply_url": "https://ext.com/1",
        }
        schema = job_posting_schema_dict(job, "https://openjobs.com.au/jobs/1")
        self.assertFalse(schema["directApply"])

    def test_no_street_in_schema(self):
        job = {
            "id": 7,
            "title": "Analyst",
            "company": "Co",
            "location": "15 Industrial Ave, Brisbane, QLD, Australia",
            "description": "Role desc",
            "work_type": "full_time",
            "created_at": "2026-01-15T12:00:00",
        }
        schema = job_posting_schema_dict(job, "https://openjobs.com.au/jobs/7")
        addr = schema["jobLocation"]["address"]
        self.assertNotIn("streetAddress", addr)
        self.assertEqual(addr["addressLocality"], "Brisbane")


if __name__ == "__main__":
    unittest.main()