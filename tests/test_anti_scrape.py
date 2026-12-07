#!/usr/bin/env python3
"""Unit tests for anti_scrape module."""
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import anti_scrape as asc
import robots_txt as rt


class TestUserAgentFilter(unittest.TestCase):
    def test_blocks_gptbot(self):
        decision, reason = asc.classify_user_agent("Mozilla GPTBot/1.0", "8.8.8.8")
        self.assertEqual(decision, "block")
        self.assertIn("gptbot", reason)

    def test_blocks_curl(self):
        decision, _ = asc.classify_user_agent("curl/8.0", "1.2.3.4")
        self.assertEqual(decision, "block")

    def test_allows_normal_browser(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
        decision, _ = asc.classify_user_agent(ua, "1.2.3.4")
        self.assertEqual(decision, "allow")

    def test_allowlist_imports_account(self):
        decision, reason = asc.classify_user_agent("OpenJobs Imports/1.0", "203.0.113.9")
        self.assertEqual(decision, "allow")
        self.assertEqual(reason, "allowlist")


class TestSearchEngineDns(unittest.TestCase):
    def test_verified_googlebot(self):
        def ptr(_ip):
            return " crawl-66-249-66-1.googlebot.com"

        def resolve(_host):
            return (_host, [], ["66.249.66.1"])

        verified, reason = asc.verify_search_engine_bot(
            "66.249.66.1",
            "Mozilla/5.0 (compatible; Googlebot/2.1)",
            ptr_lookup=ptr,
            resolve_host=resolve,
        )
        self.assertTrue(verified)
        self.assertEqual(reason, "dns_verified")

    def test_fake_googlebot_fail_open(self):
        def ptr(_ip):
            return "evil.example.com"

        def resolve(_host):
            return (_host, [], ["1.2.3.4"])

        verified, _ = asc.verify_search_engine_bot(
            "1.2.3.4",
            "Googlebot",
            ptr_lookup=ptr,
            resolve_host=resolve,
        )
        self.assertFalse(verified)

    def test_dns_error_fail_open(self):
        def ptr(_ip):
            raise OSError("no dns")

        decision, reason = asc.classify_user_agent(
            "Mozilla/5.0 (compatible; Googlebot/2.1)",
            "66.249.66.1",
            ptr_lookup=ptr,
            resolve_host=ptr,
        )
        self.assertEqual(decision, "allow_rate_limit")
        self.assertEqual(reason, "dns_error")


class TestHoneypotBan(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self._tmp.close()
        os.environ["SCRAPE_BLOCKLIST_DB"] = self._tmp.name
        asc._ban_schema_ready = False

    def tearDown(self):
        os.unlink(self._tmp.name)

    def test_ban_and_expire(self):
        asc.ban_ip("198.51.100.2", "honeypot", duration_seconds=1)
        banned, _ = asc.is_ip_banned("198.51.100.2")
        self.assertTrue(banned)
        time.sleep(1.1)
        banned2, _ = asc.is_ip_banned("198.51.100.2")
        self.assertFalse(banned2)


class TestRobotsTxt(unittest.TestCase):
    @patch.dict(os.environ, {"APP_ENV": "production", "APP_URL": "https://openjobs.com.au"}, clear=False)
    def test_production_allows_googlebot(self):
        body = rt._production_robots()
        self.assertIn("User-agent: Googlebot", body)
        self.assertIn("User-agent: GPTBot", body)
        self.assertIn("Disallow: /api/", body)

    @patch.dict(os.environ, {"APP_ENV": "staging", "APP_URL": "https://staging.openjobs.com.au"}, clear=False)
    def test_staging_blocks_all(self):
        with patch.object(rt, "_is_staging", return_value=True):
            body = rt._staging_robots()
        self.assertIn("Disallow: /", body)


class TestFlaskIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("JWT_SECRET", "test-secret-for-unittest")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.close()
        cls.db_path = tmp.name
        os.environ["DATABASE_URL"] = cls.db_path
        os.environ["SCRAPE_BLOCKLIST_DB"] = cls.db_path

        api_dir = os.path.join(os.path.dirname(__file__), "..", "api")
        sys.path.insert(0, api_dir)
        import importlib
        import server as srv

        importlib.reload(srv)
        cls.app = srv.app
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        os.unlink(cls.db_path)

    def test_scraper_gets_403_on_api(self):
        r = self.client.get(
            "/api/jobs",
            headers={
                "User-Agent": "python-requests/2.31.0",
                "X-Forwarded-For": "8.8.8.8",
            },
        )
        self.assertEqual(r.status_code, 403)

    def test_browser_allowed_health(self):
        r = self.client.get(
            "/api/health",
            headers={"User-Agent": "Mozilla/5.0 Chrome/120.0"},
        )
        self.assertEqual(r.status_code, 200)

    def test_honeypot_bans_ip(self):
        hp = asc.honeypot_path()
        ip = "8.8.4.4"
        r = self.client.get(
            hp,
            headers={
                "User-Agent": "Mozilla/5.0 Chrome/120.0",
                "X-Forwarded-For": ip,
            },
        )
        self.assertEqual(r.status_code, 403)
        banned, _ = asc.is_ip_banned(ip)
        self.assertTrue(banned)

    def test_tdm_header_present(self):
        r = self.client.get("/api/health", headers={"User-Agent": "OpenJobs-Internal/1.0"})
        self.assertEqual(r.headers.get("tdm-reservation"), "1")


if __name__ == "__main__":
    unittest.main()