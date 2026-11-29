"""Lightweight API smoke tests (PR #2 parity)."""
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
sys.path.insert(0, _ROOT)


class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._db = os.path.join(cls._tmpdir.name, 'test.db')
        os.environ['SQLITE_PATH'] = cls._db
        os.environ.setdefault('JWT_SECRET', 'test-secret')
        os.environ.setdefault('SECRET_KEY', 'test-secret')
        os.environ.setdefault('FLASK_ENV', 'development')

        import db_schema
        db_schema.init_db(cls._db)

        import server as server_mod
        cls.app = server_mod.app
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def test_health(self):
        r = self.client.get('/api/health')
        self.assertEqual(r.status_code, 200)

    def test_get_jobs_not_405(self):
        r = self.client.get('/api/jobs')
        self.assertEqual(r.status_code, 200)
        body = json.loads(r.data)
        self.assertIn('jobs', body)
        self.assertIn('pagination', body)

    def test_register_and_login(self):
        reg = self.client.post(
            '/api/auth/register',
            json={'name': 'Test User', 'email': 'test@example.com', 'password': 'Secret1a', 'role': 'user'},
        )
        self.assertEqual(reg.status_code, 201)
        login = self.client.post(
            '/api/auth/login',
            json={'email': 'test@example.com', 'password': 'Secret1a'},
        )
        self.assertEqual(login.status_code, 200)
        data = json.loads(login.data)
        self.assertTrue(data.get('success'))
        self.assertIn('token', data)

    def test_robots_allow_production(self):
        with unittest.mock.patch.dict(
            os.environ,
            {'ROBOTS_DISALLOW_ALL': 'false', 'FLASK_ENV': 'production', 'APP_URL': 'https://openjobs.com.au'},
            clear=False,
        ):
            from importlib import reload
            import robots_txt
            reload(robots_txt)
            with self.app.app_context():
                resp = robots_txt.get_robots_txt()
            body = resp.get_data()
            self.assertIn(b'Allow: /', body)
            self.assertIn(b'Sitemap: https://openjobs.com.au/sitemap.xml', body)

    def test_expired_job_returns_410(self):
        import db_schema
        from datetime import datetime, timedelta

        con = db_schema.connect(self._db)
        past = (datetime.now() - timedelta(days=2)).isoformat()
        now = datetime.now().isoformat()
        con.execute(
            """INSERT INTO jobs (title, company, location, description, is_active, created_at, expires_at)
               VALUES (?,?,?,?,1,?,?)""",
            ("Past", "Co", "Sydney", "Desc", now, past),
        )
        con.commit()
        jid = con.execute("SELECT id FROM jobs").fetchone()[0]
        con.close()
        r = self.client.get(f"/api/jobs/{jid}")
        self.assertEqual(r.status_code, 410)

    def test_robots_block_staging(self):
        with unittest.mock.patch.dict(os.environ, {'FLASK_ENV': 'staging'}, clear=False):
            from importlib import reload
            import robots_txt
            reload(robots_txt)
            with self.app.app_context():
                resp = robots_txt.get_robots_txt()
            self.assertIn(b'Disallow: /', resp.get_data())


if __name__ == '__main__':
    unittest.main()