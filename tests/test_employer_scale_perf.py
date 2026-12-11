"""Performance smoke against seeded employer data (skipped if no seed DB)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))
sys.path.insert(0, _ROOT)


class EmployerScalePerfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._db = os.path.join(cls._tmpdir.name, "scale.db")
        env = {**os.environ, "SQLITE_PATH": cls._db, "FLASK_ENV": "development"}
        subprocess.check_call(
            [sys.executable, os.path.join(_ROOT, "scripts/seed_employer_scale.py"), "--db", cls._db, "--count", "1000"],
            env=env,
        )
        os.environ["SQLITE_PATH"] = cls._db
        os.environ.setdefault("JWT_SECRET", "test-secret")
        os.environ.setdefault("SECRET_KEY", "test-secret")
        import db_schema

        db_schema.init_db(cls._db)
        import server as server_mod

        server_mod.DB_PATH = cls._db
        cls.app = server_mod.app
        cls.client = cls.app.test_client()
        import jwt

        import sqlite3

        emp_id = sqlite3.connect(cls._db).execute(
            "SELECT id FROM users WHERE email='scale.employer@openjobs.dev'"
        ).fetchone()[0]
        cls.token = jwt.encode(
            {"user_id": emp_id, "role": "employer", "employer_id": emp_id, "email": "scale.employer@openjobs.dev"},
            server_mod.JWT_SECRET,
            algorithm="HS256",
        )

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    def test_list_page_under_budget(self):
        job = self.client.get("/api/employer/applications", headers=self._headers()).get_json()["jobs"][0]
        t0 = time.perf_counter()
        r = self.client.get(
            f"/api/employer/applications?job_id={job['id']}&limit=25&page=1",
            headers=self._headers(),
        )
        ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertLessEqual(len(body["applications"]), 25)
        self.assertGreaterEqual(body["pagination"]["total"], 50)
        self.assertLess(ms, 2500, f"list page too slow: {ms:.0f}ms")

    def test_bulk_select_all_matching(self):
        job = self.client.get("/api/employer/applications", headers=self._headers()).get_json()["jobs"][0]
        r = self.client.post(
            "/api/employer/applications/bulk-status",
            headers=self._headers(),
            json={
                "select_all_matching": True,
                "filters": {"job_id": job["id"], "stage": "pending"},
                "status": "reviewing",
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.get_json()["updated"], 0)

    def test_screening_filter(self):
        jobs = self.client.get("/api/employer/applications", headers=self._headers()).get_json()["jobs"]
        job = next(j for j in jobs if j["title"] == "Platform Engineer")
        qs = self.client.get(f"/api/jobs/{job['id']}/screening-questions").get_json()["questions"]
        if not qs:
            self.skipTest("no screening question seeded")
        q = qs[0]
        body = self.client.get(
            f"/api/employer/applications?job_id={job['id']}&screening_{q['id']}=yes&limit=10",
            headers=self._headers(),
        ).get_json()
        self.assertGreater(body["pagination"]["total"], 0)

    def test_benchmark_script_runs(self):
        import re

        out = subprocess.check_output(
            [sys.executable, os.path.join(_ROOT, "scripts/benchmark_employer_scale.py"), "--db", self._db],
            text=True,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "SQLITE_PATH": self._db, "JWT_SECRET": os.environ.get("JWT_SECRET", "test-secret")},
        )
        m = re.search(r"\{[\s\S]*\}\s*$", out.strip())
        self.assertIsNotNone(m, f"benchmark output not JSON: {out[:200]}")
        data = json.loads(m.group())
        self.assertIn("timings_ms", data)


if __name__ == "__main__":
    unittest.main()