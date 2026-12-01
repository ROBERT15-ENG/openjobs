"""Scraper unit tests (no live network)."""
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.constants import DISCLAIMER
from scraper.dedupe import dedupe_in_memory, filter_existing, job_key, load_existing_keys
from scraper.description_format import format_description
from scraper.industry_cap import apply_caps
from scraper.location_clean import clean_location
from scraper.robots import RobotsCache
from scraper.visa_rubric import assess_visa_sponsorship
from scraper.closing_date import closes_too_soon
from scraper.http_client import PoliteHttpClient


class VisaRubricTests(unittest.TestCase):
    def test_exclude_no_sponsorship(self):
        a = assess_visa_sponsorship("Nurse", "Must have full work rights. No visa sponsorship.")
        self.assertFalse(a.include)
        self.assertEqual(a.sponsorship_likelihood, 0)

    def test_score_75(self):
        a = assess_visa_sponsorship("Analyst", "Visa sponsorship is available for overseas applicants.")
        self.assertTrue(a.include)
        self.assertEqual(a.sponsorship_likelihood, 75)
        self.assertTrue(a.quote)

    def test_overseas_welcome_20(self):
        a = assess_visa_sponsorship("Chef", "Overseas applicants welcome to apply.")
        self.assertTrue(a.include)
        self.assertEqual(a.sponsorship_likelihood, 20)

    def test_exclude_not_available(self):
        a = assess_visa_sponsorship(
            "Officer",
            "You must have current valid work rights. Visa sponsorship is not available for this role.",
        )
        self.assertFalse(a.include)


class LocationTests(unittest.TestCase):
    def test_strips_street_and_postcode(self):
        raw = "PO Box 12, 88 King Street, Sydney NSW 2000, Australia"
        out = clean_location(raw)
        self.assertNotIn("2000", out or "")
        self.assertIn("Sydney", out or "")


class DescriptionFooterTests(unittest.TestCase):
    def test_order(self):
        desc = format_description(
            "Role summary",
            60,
            "sponsorship may be available",
            "https://co.example/job/1",
        )
        lines = [ln for ln in desc.split("\n\n") if ln]
        self.assertEqual(lines[-1], "Apply on the employer site: https://co.example/job/1")
        self.assertEqual(lines[-2], DISCLAIMER)
        self.assertTrue(lines[-3].startswith("Sponsorship likelihood: 60/100"))


class RobotsTests(unittest.TestCase):
    def test_disallowed_path(self):
        fixture = os.path.join(os.path.dirname(__file__), "fixtures", "robots_disallow.txt")
        client = PoliteHttpClient()
        robots = RobotsCache(client)
        with mock.patch.object(client, "get") as mget:
            mget.return_value = mock.Mock(status_code=200, text=open(fixture, encoding="utf-8").read())
            allowed = robots.can_fetch(
                "https://example.org",
                "https://example.org/private/secret",
                "OpenJobsVisaScraper/1.0",
            )
            self.assertFalse(allowed)
            allowed_jobs = robots.can_fetch(
                "https://example.org",
                "https://example.org/jobs/list",
                "OpenJobsVisaScraper/1.0",
            )
            self.assertTrue(allowed_jobs)


class IndustryCapTests(unittest.TestCase):
    def test_cap_per_industry(self):
        jobs = [
            {"title": f"J{i}", "industry": "Mining", "category": "Mining"}
            for i in range(25)
        ]
        capped = apply_caps(jobs, max_total=100, max_per_industry=20)
        self.assertEqual(len(capped), 20)


class DedupeTests(unittest.TestCase):
    def test_title_company_and_url(self):
        jobs = [
            {"title": "A", "company": "Co", "apply_url": "https://x/1"},
            {"title": "A", "company": "Co", "apply_url": "https://x/1"},
            {"title": "B", "company": "Co", "apply_url": None},
        ]
        self.assertEqual(len(dedupe_in_memory(jobs)), 2)

    def test_sqlite_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.db")
            con = sqlite3.connect(path)
            con.execute(
                "CREATE TABLE jobs (id INTEGER PRIMARY KEY, title TEXT, company TEXT, apply_url TEXT, is_active INT)"
            )
            con.execute(
                "INSERT INTO jobs (title, company, apply_url, is_active) VALUES (?,?,?,1)",
                ("Nurse", "Acme", "https://employer.test/nurse"),
            )
            con.commit()
            con.close()
            keys = load_existing_keys(path)
            jobs = [{"title": "Nurse", "company": "Acme", "apply_url": "https://employer.test/nurse"}]
            self.assertEqual(filter_existing(jobs, keys), [])
            self.assertEqual(job_key("Nurse", "Acme", "https://employer.test/nurse"), ("url", "https://employer.test/nurse"))


class ClosingDateTests(unittest.TestCase):
    def test_closes_within_three_days(self):
        soon = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT23:59:59Z")
        self.assertTrue(closes_too_soon("", soon, min_days=3))


if __name__ == "__main__":
    unittest.main()