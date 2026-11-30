"""Sponsor slot API tests."""
import json
import os
import sys
import tempfile
import unittest

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))
sys.path.insert(0, _ROOT)


class SponsorApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._db = os.path.join(cls._tmpdir.name, "sponsors.db")
        os.environ["SQLITE_PATH"] = cls._db
        os.environ.setdefault("JWT_SECRET", "test-secret")
        os.environ.setdefault("SECRET_KEY", "test-secret")
        os.environ.setdefault("FLASK_ENV", "development")

        import db_schema

        db_schema.init_db(cls._db)

        import server as server_mod

        server_mod.DB_PATH = cls._db
        db_schema.init_db(cls._db)
        cls.app = server_mod.app
        cls.client = cls.app.test_client()

        cls.client.post(
            "/api/auth/register",
            json={
                "name": "Admin",
                "email": "admin@openjobs.test",
                "password": "Secret1aB",
                "role": "user",
            },
        )
        db_schema.make_admin(cls._db, "admin@openjobs.test")

        login = cls.client.post(
            "/api/auth/login",
            json={"email": "admin@openjobs.test", "password": "Secret1aB"},
        )
        cls.admin_token = json.loads(login.data).get("token")
        if not cls.admin_token:
            raise RuntimeError("admin login failed in test setup")

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def _admin_headers(self):
        return {"Authorization": f"Bearer {self.admin_token}", "Content-Type": "application/json"}

    def test_public_empty_when_no_sponsor(self):
        r = self.client.get("/api/sponsors?slot=search_infeed")
        self.assertEqual(r.status_code, 200)
        data = json.loads(r.data)
        self.assertIsNone(data.get("sponsor"))

    def test_admin_create_list_and_public(self):
        body = {
            "name": "SkyPath Airlines",
            "logo_url": "https://example.com/logo.png",
            "link_url": "https://example.com/careers",
            "tagline": "Hiring on visa routes",
            "slot_type": "search_infeed",
            "active": True,
        }
        created = self.client.post(
            "/api/admin/sponsors",
            headers=self._admin_headers(),
            json=body,
        )
        self.assertEqual(created.status_code, 201)
        sid = json.loads(created.data)["sponsor"]["id"]

        pub = self.client.get("/api/sponsors?slot=search_infeed")
        self.assertEqual(pub.status_code, 200)
        sponsor = json.loads(pub.data).get("sponsor")
        self.assertEqual(sponsor["name"], "SkyPath Airlines")

        ev = self.client.post(
            "/api/sponsors/events",
            json={"sponsor_id": sid, "event": "impression"},
        )
        self.assertEqual(ev.status_code, 200)

        report = self.client.get(
            "/api/admin/sponsors/report",
            headers=self._admin_headers(),
        )
        self.assertEqual(report.status_code, 200)
        reps = json.loads(report.data)["sponsors"]
        match = next(s for s in reps if s["id"] == sid)
        self.assertGreaterEqual(match["impressions"], 1)

        off = self.client.post(
            f"/api/admin/sponsors/{sid}/deactivate",
            headers=self._admin_headers(),
        )
        self.assertEqual(off.status_code, 200)
        pub2 = self.client.get("/api/sponsors?slot=search_infeed")
        self.assertIsNone(json.loads(pub2.data).get("sponsor"))


if __name__ == "__main__":
    unittest.main()