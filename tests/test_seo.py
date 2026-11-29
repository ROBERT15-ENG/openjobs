"""SEO helpers — expiry, locations, robots, canonical base URL."""
import os
import sys
import unittest
import unittest.mock
from datetime import datetime, timedelta

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, _ROOT)

from job_visibility import job_is_expired, job_is_listable, job_publication_status, MAX_JOB_AGE_DAYS
from job_location import parse_job_location
from job_dates import infer_date_posted
from seo_utils import get_site_url, canonical_url, job_listing_jsonld_object


class JobVisibilityTests(unittest.TestCase):
    def test_expired_by_close_date(self):
        job = {
            "is_active": 1,
            "expires_at": (datetime.now() - timedelta(days=1)).isoformat(),
            "created_at": "2026-01-01",
        }
        self.assertTrue(job_is_expired(job))
        self.assertFalse(job_is_listable(job))

    def test_open_without_close_date(self):
        job = {
            "is_active": 1,
            "expires_at": None,
            "created_at": datetime.now().isoformat(),
        }
        self.assertFalse(job_is_expired(job))

    def test_stale_without_close_date(self):
        old = datetime.now() - timedelta(days=MAX_JOB_AGE_DAYS + 5)
        job = {"is_active": 1, "expires_at": None, "created_at": old.isoformat()}
        self.assertTrue(job_is_expired(job))
        self.assertEqual(job_publication_status(job), "gone")

    def test_inactive_not_found(self):
        job = {"is_active": 0, "created_at": datetime.now().isoformat()}
        self.assertEqual(job_publication_status(job), "not_found")


class LocationParserTests(unittest.TestCase):
    def test_au_colon_format(self):
        p = parse_job_location("AU: Melbourne: (260 Burwood Rd)")
        self.assertEqual(p.get("addressLocality"), "Melbourne")
        self.assertEqual(p.get("streetAddress"), "260 Burwood Rd")
        self.assertEqual(p.get("addressCountry"), "AU")

    def test_city_region_comma(self):
        p = parse_job_location("Sydney, NSW")
        self.assertEqual(p.get("addressLocality"), "Sydney")
        self.assertEqual(p.get("addressRegion"), "NSW")


class PostedDateTests(unittest.TestCase):
    def test_posted_at_wins(self):
        job = {"posted_at": "2021-02-18", "created_at": "2026-10-11", "description": ""}
        self.assertEqual(infer_date_posted(job), "2021-02-18")

    def test_iso_in_description(self):
        job = {"created_at": "2026-10-11", "description": "Role listed 2020-05-01 on partner site."}
        self.assertEqual(infer_date_posted(job), "2020-05-01")


class SiteUrlTests(unittest.TestCase):
    def test_canonical_from_env(self):
        with unittest.mock.patch.dict(
            os.environ,
            {"APP_URL": "https://staging.openjobs.com.au"},
            clear=False,
        ):
            self.assertEqual(get_site_url(), "https://staging.openjobs.com.au")
            self.assertEqual(canonical_url("/jobs/2"), "https://staging.openjobs.com.au/jobs/2")

    def test_jsonld_remote_telecommute(self):
        with unittest.mock.patch.dict(os.environ, {"APP_URL": "https://openjobs.com.au"}, clear=False):
            job = {
                "id": 2,
                "title": "Engineer",
                "company": "Co",
                "location": "Remote",
                "work_arrangement": "remote",
                "created_at": "2026-01-01",
                "description": "x",
                "salary_min": 130000,
                "salary_max": 160000,
                "salary_currency": "AUD",
                "expires_at": "2026-12-01",
            }
            schema = job_listing_jsonld_object(job, "https://openjobs.com.au/jobs/2")
            self.assertEqual(schema["jobLocationType"], "TELECOMMUTE")
            self.assertEqual(schema["identifier"]["value"], "2")
            self.assertIn("baseSalary", schema)
            self.assertEqual(schema["validThrough"], "2026-12-01")


class RobotsStagingTests(unittest.TestCase):
    def test_staging_disallow_all(self):
        with unittest.mock.patch.dict(os.environ, {"FLASK_ENV": "staging"}, clear=False):
            from importlib import reload
            import robots_txt

            reload(robots_txt)
            import flask

            app = flask.Flask(__name__)
            with app.app_context():
                body = robots_txt.get_robots_txt().get_data(as_text=True)
            self.assertIn("Disallow: /", body)
            self.assertNotIn("Sitemap:", body)


if __name__ == "__main__":
    unittest.main()