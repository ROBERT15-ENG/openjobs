"""Scraper unit tests (no live network)."""
import json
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
from scraper.visa_rubric import (
    VisaAssessment,
    assess_visa_sponsorship,
    format_sponsorship_line,
    rewrite_sponsorship_likelihood_text,
    sponsorship_likelihood_label,
)
from scraper.closing_date import closes_too_soon
from scraper.http_client import PoliteHttpClient
from scraper.adapters.smartrecruiters import SmartRecruitersAdapter
from scraper.import_db import import_batch_file
from scraper.db_schema import jobs_table_columns


class SponsorshipLabelTests(unittest.TestCase):
    def test_score_labels(self):
        self.assertEqual(
            sponsorship_likelihood_label(75),
            "Sponsorship offered to eligible candidates",
        )
        self.assertEqual(sponsorship_likelihood_label(0), "Employer says no sponsorship")

    def test_onshore_label(self):
        self.assertEqual(
            sponsorship_likelihood_label(75, onshore_only=True),
            "Onshore applicants only",
        )

    def test_rewrite_legacy_description(self):
        raw = (
            "Summary.\n\n"
            "Sponsorship likelihood: 75/100\n\n"
            "Our sponsorship likelihood score for this listing is 75/100 based only on that wording."
        )
        out = rewrite_sponsorship_likelihood_text(raw)
        self.assertIn(format_sponsorship_line(75), out)
        self.assertNotIn("/100", out)
        self.assertIn("sponsorship label", out.lower())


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
        self.assertIn(format_sponsorship_line(75), lines)
        self.assertNotIn("/100", desc)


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


class SmartRecruitersAdapterTests(unittest.TestCase):
    _ROBOTS = "User-agent: *\nAllow: /\n"
    _LISTING = """
    <html><body>
    <a href="/AcmeCorp/1234567890">Role</a>
    </body></html>
    """
    _JOB_PAGE = """
    <html><head>
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Engineer","description":"<p>Visa sponsorship available.</p>",
     "url":"https://jobs.smartrecruiters.com/AcmeCorp/1234567890",
     "jobLocation":{"address":{"addressLocality":"Sydney","addressRegion":"NSW","addressCountry":"AU"}}}
    </script></head></html>
    """

    def test_public_pages_only_no_api(self):
        client = PoliteHttpClient()
        robots = RobotsCache(client)
        adapter = SmartRecruitersAdapter(client, robots)

        def fake_get(url, **kwargs):
            if "robots.txt" in url:
                return mock.Mock(status_code=200, text=self._ROBOTS)
            if url.endswith("/AcmeCorp/1234567890"):
                return mock.Mock(status_code=200, text=self._JOB_PAGE)
            if "api.smartrecruiters.com" in url:
                raise AssertionError("API host must not be requested")
            return mock.Mock(status_code=200, text=self._LISTING)

        employer = {
            "id": "acme",
            "company": "Acme",
            "smartrecruiters_company_id": "AcmeCorp",
            "careers_url": "https://jobs.smartrecruiters.com/AcmeCorp",
        }
        with mock.patch.object(client, "get", side_effect=fake_get):
            jobs = adapter.fetch_jobs(employer, limit=5)
        self.assertEqual(len(jobs), 1)
        self.assertIn("visa sponsorship", jobs[0].description.lower())
        self.assertNotIn("api.smartrecruiters.com", jobs[0].apply_url)

    def test_fail_closed_when_robots_unreadable(self):
        client = PoliteHttpClient()
        robots = RobotsCache(client)
        adapter = SmartRecruitersAdapter(client, robots)
        with mock.patch.object(client, "get") as mget:
            mget.return_value = mock.Mock(status_code=503, text="")
            jobs = adapter.fetch_jobs(
                {
                    "company": "Acme",
                    "smartrecruiters_company_id": "AcmeCorp",
                    "careers_url": "https://jobs.smartrecruiters.com/AcmeCorp",
                },
                limit=3,
            )
        self.assertEqual(jobs, [])


class MainSchemaImportTests(unittest.TestCase):
    def _main_jobs_ddl(self) -> str:
        return """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name TEXT, email TEXT, password_hash TEXT, role TEXT, created_at TEXT
        );
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT, company TEXT, location TEXT, description TEXT,
            salary TEXT, category TEXT, is_active INT, created_at TEXT,
            work_type TEXT, work_arrangement TEXT,
            salary_min REAL, salary_max REAL, salary_currency TEXT,
            search_summary TEXT, selling_points TEXT, video_url TEXT,
            expires_at TEXT, skills TEXT, employer_id INT,
            company_rating REAL, is_featured INT
        );
        """

    def test_import_adds_apply_url_and_inserts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "jobs.db")
            con = sqlite3.connect(path)
            con.executescript(self._main_jobs_ddl())
            con.commit()
            con.close()

            batch = os.path.join(tmp, "batch.json")
            with open(batch, "w", encoding="utf-8") as fh:
                os_json = {
                    "jobs": [
                        {
                            "title": "Nurse",
                            "company": "Acme Health",
                            "location": "Perth, WA, Australia",
                            "description": "Summary only.\n\nApply on the employer site: https://employer.test/nurse",
                            "apply_url": "https://employer.test/nurse",
                            "category": "Healthcare/Nursing",
                            "visa_sponsorship": True,
                            "sponsorship_likelihood": 75,
                        }
                    ]
                }
                json.dump(os_json, fh)

            result = import_batch_file(path, batch)
            self.assertEqual(result["inserted"], 1)

            con = sqlite3.connect(path)
            cols = jobs_table_columns(con)
            self.assertIn("apply_url", cols)
            row = con.execute("SELECT apply_url FROM jobs WHERE title = 'Nurse'").fetchone()
            self.assertEqual(row[0], "https://employer.test/nurse")
            con.close()


if __name__ == "__main__":
    unittest.main()