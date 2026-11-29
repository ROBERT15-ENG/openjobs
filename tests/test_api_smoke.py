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
            self.assertIn(b'Allow: /', resp.get_data())

    @unittest.mock.patch('server.notify_employer_new_application')
    def test_quick_apply_calls_employer_notify(self, notify):
        import datetime
        import jwt
        import server as server_mod
        from db import connect

        con = connect(os.environ['SQLITE_PATH'])
        now = datetime.datetime.now().isoformat()
        con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed) VALUES (?, ?, ?, ?, 1)",
            ('Employer One', 'emp-smoke@example.com', 'x', 'employer'),
        )
        con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed) VALUES (?, ?, ?, ?, 1)",
            ('Seeker', 'seek-smoke@example.com', 'x', 'user'),
        )
        emp_id = con.execute("SELECT id FROM users WHERE email='emp-smoke@example.com'").fetchone()[0]
        seeker_id = con.execute("SELECT id FROM users WHERE email='seek-smoke@example.com'").fetchone()[0]
        con.execute(
            """INSERT INTO jobs (title, company, location, description, employer_id, is_active, created_at)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            ('Role', 'Co', 'Sydney', 'Desc', emp_id, now),
        )
        job_id = con.execute('SELECT last_insert_rowid()').fetchone()[0]
        con.commit()
        con.close()

        token = jwt.encode(
            {'user_id': seeker_id, 'role': 'user', 'email': 'seek-smoke@example.com'},
            server_mod.JWT_SECRET,
            algorithm='HS256',
        )
        r = self.client.post(
            f'/api/apply/{job_id}',
            headers={'Authorization': f'Bearer {token}'},
        )
        self.assertEqual(r.status_code, 200)
        notify.assert_called_once()

    def test_notifications_unread_and_mark_read(self):
        import datetime
        import jwt
        import server as server_mod
        from db import connect

        con = connect(os.environ['SQLITE_PATH'])
        con.execute(
            "INSERT INTO users (name, email, role, password_hash) VALUES ('Emp N', 'emp-notif@test.com', 'employer', 'x')"
        )
        emp_id = con.execute("SELECT id FROM users WHERE email='emp-notif@test.com'").fetchone()[0]
        now = datetime.datetime.now().isoformat()
        con.execute(
            "INSERT INTO notifications (user_id, kind, title, body, created_at) VALUES (?, 'application', 'Hi', 'Body', ?)",
            (emp_id, now),
        )
        con.commit()
        con.close()

        token = jwt.encode(
            {'user_id': emp_id, 'role': 'employer', 'email': 'emp-notif@test.com', 'employer_id': emp_id},
            server_mod.JWT_SECRET,
            algorithm='HS256',
        )
        headers = {'Authorization': f'Bearer {token}'}
        self.assertEqual(
            self.client.get('/api/notifications/unread-count', headers=headers).get_json()['unread'],
            1,
        )
        nid = self.client.get('/api/notifications', headers=headers).get_json()['notifications'][0]['id']
        self.client.patch(f'/api/notifications/{nid}/read', headers=headers)
        self.assertEqual(
            self.client.get('/api/notifications/unread-count', headers=headers).get_json()['unread'],
            0,
        )

    def test_employer_applications_filters_and_notes(self):
        import datetime
        import jwt
        import server as server_mod
        from db import connect

        con = connect(os.environ['SQLITE_PATH'])
        now = datetime.datetime.now().isoformat()
        con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed) "
            "VALUES ('Emp Apps', 'emp-apps@test.com', 'x', 'employer', 1)"
        )
        con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed, visa_status) "
            "VALUES ('Seek One', 'seek1@test.com', 'x', 'user', 1, 'needs_sponsorship')"
        )
        emp_id = con.execute("SELECT id FROM users WHERE email='emp-apps@test.com'").fetchone()[0]
        seek_id = con.execute("SELECT id FROM users WHERE email='seek1@test.com'").fetchone()[0]
        con.execute(
            """INSERT INTO jobs (title, company, location, description, employer_id, is_active, created_at)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            ('Dev', 'Co', 'Nairobi', 'x', emp_id, now),
        )
        job_id = con.execute('SELECT last_insert_rowid()').fetchone()[0]
        con.execute(
            """INSERT INTO applications (user_id, job_id, status, applied_at)
               VALUES (?, ?, 'pending', ?)""",
            (seek_id, job_id, now),
        )
        app_id = con.execute('SELECT last_insert_rowid()').fetchone()[0]
        con.commit()
        con.close()

        token = jwt.encode(
            {
                'user_id': emp_id,
                'role': 'employer',
                'email': 'emp-apps@test.com',
                'employer_id': emp_id,
            },
            server_mod.JWT_SECRET,
            algorithm='HS256',
        )
        headers = {'Authorization': f'Bearer {token}'}
        body = self.client.get('/api/employer/applications?visa_needed=1', headers=headers).get_json()
        self.assertEqual(len(body['applications']), 1)
        self.assertTrue(body['applications'][0]['is_new'])
        self.assertIn('stage_counts', body)

        patch = self.client.patch(
            f'/api/applications/{app_id}',
            headers=headers,
            json={'employer_notes': 'Strong CV', 'employer_rating': 4, 'mark_seen': True},
        )
        self.assertEqual(patch.status_code, 200)
        self.assertEqual(patch.get_json()['application']['employer_rating'], 4)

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