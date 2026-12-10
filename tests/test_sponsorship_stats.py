#!/usr/bin/env python3
"""Unit tests for live sponsorship statistics aggregation."""
import datetime
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from sponsorship_stats import (  # noqa: E402
    SPONSORSHIP_STATS_TTL_DEFAULT_SEC,
    build_sponsorship_stats,
    fetch_live_job_rows,
    get_likelihood,
    is_onshore_only,
    likelihood_from_text,
    likelihood_tier,
    parse_australian_state,
    parse_country,
    sponsorship_stats_cache_note,
)
from server import app  # noqa: E402


def _make_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            company TEXT,
            location TEXT,
            description TEXT,
            category TEXT,
            is_active INTEGER DEFAULT 1,
            expires_at TEXT,
            search_summary TEXT,
            selling_points TEXT,
            work_type TEXT,
            work_arrangement TEXT,
            sponsorship_likelihood INTEGER,
            onshore_only INTEGER,
            country TEXT,
            state TEXT
        );
        """
    )
    return conn


class SponsorshipStatsLogicTests(unittest.TestCase):
    def test_likelihood_tiers(self):
        self.assertEqual(likelihood_tier(95), "90")
        self.assertEqual(likelihood_tier(80), "75")
        self.assertEqual(likelihood_tier(None), "unrated")
        self.assertEqual(likelihood_tier(10), "0")

    def test_text_likelihood_positive_and_negative(self):
        self.assertEqual(
            likelihood_from_text("we offer visa sponsorship available for the right candidate"),
            90,
        )
        self.assertEqual(likelihood_from_text("no sponsorship available"), 0)
        self.assertIsNone(likelihood_from_text("great role with python and django"))

    def test_stored_likelihood_preferred(self):
        job = {"sponsorship_likelihood": 85, "title": "x", "description": "no sponsorship"}
        self.assertEqual(get_likelihood(job, {"sponsorship_likelihood"}), 85)

    def test_onshore_detection(self):
        job = {
            "title": "Engineer",
            "description": "Must be in Australia with full working rights in Australia",
        }
        self.assertTrue(is_onshore_only(job, set()))
        job2 = {"onshore_only": 1, "title": "X", "description": ""}
        self.assertTrue(is_onshore_only(job2, {"onshore_only"}))

    def test_geography_parsing(self):
        au_job = {"location": "Sydney, NSW, Australia", "country": None}
        self.assertEqual(parse_country(au_job), "Australia")
        self.assertEqual(parse_australian_state(au_job), "NSW")
        ke_job = {"location": "Nairobi, Kenya"}
        self.assertEqual(parse_country(ke_job), "Kenya")

    def test_build_stats_aggregation(self):
        jobs = [
            {
                "company": "Acme",
                "category": "Software Development",
                "title": "Dev",
                "description": "Visa sponsorship available",
                "location": "Melbourne, VIC, Australia",
            },
            {
                "company": "Acme",
                "category": "Software Development",
                "title": "Dev 2",
                "description": "no sponsorship",
                "location": "Melbourne, VIC, Australia",
            },
            {
                "company": "Beta Corp",
                "category": "Healthcare",
                "title": "Nurse",
                "description": "General nursing role",
                "location": "Nairobi, Kenya",
            },
        ]
        stats = build_sponsorship_stats(
            jobs, generated_at=datetime.datetime(2026, 1, 1, 12, 0, 0)
        )
        self.assertEqual(stats["summary"]["total_live_jobs"], 3)
        self.assertEqual(stats["summary"]["rated_jobs"], 2)
        self.assertEqual(stats["summary"]["unrated_jobs"], 1)
        self.assertEqual(stats["summary"]["high_likelihood_jobs"], 1)
        self.assertEqual(stats["summary"]["distinct_employers"], 2)
        self.assertTrue(any(c["category"] == "Software Development" for c in stats["categories_by_demand"]))

    def test_empty_jobs(self):
        stats = build_sponsorship_stats([])
        self.assertEqual(stats["summary"]["total_live_jobs"], 0)
        self.assertEqual(stats["summary"]["high_likelihood_pct"], 0.0)
        self.assertEqual(stats["likelihood_tiers"][-1]["tier"], "unrated")

    def test_default_cache_ttl_is_one_day(self):
        self.assertEqual(SPONSORSHIP_STATS_TTL_DEFAULT_SEC, 86400)
        note = sponsorship_stats_cache_note(86400)
        self.assertIn("24", note)
        self.assertIn("86400", note)


class SponsorshipStatsDbTests(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(os.path.dirname(__file__), "_test_sponsorship.db")
        if os.path.exists(self.tmp):
            os.remove(self.tmp)
        conn = _make_db(self.tmp)
        future = (datetime.datetime.utcnow() + datetime.timedelta(days=30)).isoformat()
        past = (datetime.datetime.utcnow() - datetime.timedelta(days=1)).isoformat()
        rows = [
            ("Live sponsor", "Co A", "Brisbane QLD", "visa sponsorship available", "IT", 1, future),
            ("Expired", "Co B", "Kenya", "visa sponsorship", "IT", 1, past),
            ("TEST - do not apply", "Co C", "AU", "visa", "IT", 1, future),
            ("Inactive", "Co D", "AU", "visa sponsorship", "IT", 0, future),
        ]
        conn.executemany(
            """INSERT INTO jobs (title, company, location, description, category, is_active, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        conn.commit()
        conn.close()

    def tearDown(self):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def test_fetch_live_jobs_filters(self):
        conn = sqlite3.connect(self.tmp)
        conn.row_factory = sqlite3.Row
        jobs = fetch_live_job_rows(conn)
        conn.close()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Live sponsor")


class SponsorshipStatsEndpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(os.path.dirname(__file__), "_test_api_sponsorship.db")
        if os.path.exists(self.tmp):
            os.remove(self.tmp)
        conn = _make_db(self.tmp)
        future = (datetime.datetime.utcnow() + datetime.timedelta(days=10)).isoformat()
        conn.execute(
            """INSERT INTO jobs (title, company, location, description, category, is_active, expires_at)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            ("Analyst", "StatCo", "Perth, WA, Australia", "Will sponsor visa", "Finance", future),
        )
        conn.commit()
        conn.close()
        app.config["TESTING"] = True
        self._orig_db = app.config.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = self.tmp
        import server as srv  # noqa: E402

        srv.DB_PATH = self.tmp
        srv._SPONSORSHIP_STATS_CACHE["payload"] = None
        srv._SPONSORSHIP_STATS_CACHE["expires_at"] = 0.0
        self.client = app.test_client()

    def tearDown(self):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def test_api_stats_sponsorship(self):
        import server as srv

        res = self.client.get("/api/stats/sponsorship")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertIn("generated_at", body)
        self.assertIn("summary", body)
        self.assertGreaterEqual(body["summary"]["total_live_jobs"], 1)
        self.assertEqual(body["methodology"]["cache_ttl_seconds"], srv._SPONSORSHIP_STATS_TTL_SEC)
        self.assertEqual(
            res.headers.get("Cache-Control"),
            f"public, max-age={srv._SPONSORSHIP_STATS_TTL_SEC}",
        )


if __name__ == "__main__":
    unittest.main()