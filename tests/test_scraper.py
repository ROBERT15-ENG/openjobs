"""Scraper unit tests (no live network)."""
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.constants import AFFILIATION_DISCLAIMER, DISCLAIMER
from scraper.dedupe import dedupe_in_memory, filter_existing, job_key, load_existing_keys
from scraper.denylist import filter_denied, is_denied, load_denylist
from scraper.description_format import format_public_description
from scraper.employer_policy import scrape_allowed
from scraper.industry_cap import apply_caps
from scraper.location_clean import clean_location
from scraper.publish import build_published_job
from scraper.robots import RobotsCache
from scraper.sanitize import sanitize_text, truncate_to_one_sentence
from scraper.visa_rubric import VisaAssessment, assess_visa_sponsorship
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

    def test_exclude_not_available(self):
        a = assess_visa_sponsorship(
            "Officer",
            "You must have current valid work rights. Visa sponsorship is not available for this role.",
        )
        self.assertFalse(a.include)


class SanitizeTests(unittest.TestCase):
    def test_strips_email_and_phone(self):
        raw = "Contact Jane Smith at jane@example.com or 02 9123 4567."
        out = sanitize_text(raw)
        self.assertNotIn("@example.com", out)
        self.assertNotIn("9123", out)

    def test_one_sentence_quote(self):
        q = truncate_to_one_sentence("Visa sponsorship available. Also call 1800 000.")
        self.assertNotIn("1800", q)


class LocationTests(unittest.TestCase):
    def test_strips_street_and_postcode(self):
        raw = "PO Box 12, 88 King Street, Sydney NSW 2000, Australia"
        out = clean_location(raw)
        self.assertNotIn("2000", out or "")
        self.assertIn("Sydney", out or "")


class DescriptionFooterTests(unittest.TestCase):
    def test_order_and_disclaimers(self):
        desc = format_public_description(
            summary="OpenJobs summary only.",
            work_type="full time",
            work_arrangement=None,
            salary=None,
            sponsorship_quote="Visa sponsorship is available",
            close_date_display="01 January 2027",
            sponsorship_likelihood=75,
            apply_url="https://co.example/job/1",
        )
        lines = [ln for ln in desc.split("\n\n") if ln]
        self.assertEqual(lines[-1], "Apply on the employer site: https://co.example/job/1")
        self.assertEqual(lines[-2], DISCLAIMER)
        self.assertEqual(lines[-3], AFFILIATION_DISCLAIMER)
        self.assertIn("Sponsorship likelihood: 75/100", lines)


class PublishTests(unittest.TestCase):
    def test_no_full_ad_copied(self):
        employer_ad = (
            "We are the best employer in the world. " * 40
            + "Visa sponsorship is available for qualified candidates."
        )
        assessment = assess_visa_sponsorship("Engineer", employer_ad)
        job = build_published_job(
            title="Engineer",
            company="Acme",
            location="Brisbane, QLD, Australia",
            category="Engineering",
            apply_url="https://careers.acme.test/job/1",
            ad_text=employer_ad,
            valid_through=None,
            assessment=assessment,
            employer={"id": "acme", "industry": "Engineering"},
        )
        self.assertNotIn("best employer in the world", job["description"])
        self.assertIn("OpenJobs lists this role", job["summary"])


class RobotsTests(unittest.TestCase):
    def test_disallowed_path(self):
        fixture = os.path.join(os.path.dirname(__file__), "fixtures", "robots_disallow.txt")
        client = PoliteHttpClient()
        robots = RobotsCache(client)
        with open(fixture, encoding="utf-8") as fh:
            body = fh.read()
        with mock.patch.object(client, "get") as mget:
            mget.return_value = mock.Mock(status_code=200, text=body)
            self.assertFalse(
                robots.can_fetch(
                    "https://example.org",
                    "https://example.org/private/secret",
                    "OpenJobsVisaScraper/1.0",
                )
            )

    def test_fail_closed_when_unreadable(self):
        client = PoliteHttpClient()
        robots = RobotsCache(client)
        with mock.patch.object(client, "get") as mget:
            mget.return_value = mock.Mock(status_code=503, text="")
            allowed = robots.can_fetch(
                "https://blocked.example.org",
                "https://blocked.example.org/jobs",
                "OpenJobsVisaScraper/1.0",
            )
            self.assertFalse(allowed)
            self.assertEqual(robots.host_status("https://blocked.example.org"), "closed")


class EmployerPolicyTests(unittest.TestCase):
    def test_blocked_unless_written(self):
        self.assertFalse(scrape_allowed({"tos_allows_automation": "blocked"})[0])
        self.assertTrue(scrape_allowed({"tos_allows_automation": "blocked", "permission": "written"})[0])

    def test_high_risk_blocked(self):
        self.assertFalse(scrape_allowed({"tos_allows_automation": "high_risk"})[0])


class DenylistTests(unittest.TestCase):
    def test_denied_employer_id(self):
        deny = {"employers": {"unimelb"}, "urls": set()}
        job = {"employer_id": "unimelb", "apply_url": "https://x/y"}
        self.assertTrue(is_denied(job, deny))
        kept = filter_denied([job, {"employer_id": "bupa", "apply_url": "https://z"}], deny)
        self.assertEqual(len(kept), 1)


class IndustryCapTests(unittest.TestCase):
    def test_cap_per_industry(self):
        jobs = [{"title": f"J{i}", "industry": "Mining", "category": "Mining"} for i in range(25)]
        capped = apply_caps(jobs, max_total=100, max_per_industry=20)
        self.assertEqual(len(capped), 20)


class DedupeTests(unittest.TestCase):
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


class ClosingDateTests(unittest.TestCase):
    def test_closes_within_three_days(self):
        soon = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT23:59:59Z")
        self.assertTrue(closes_too_soon("", soon, min_days=3))


if __name__ == "__main__":
    unittest.main()