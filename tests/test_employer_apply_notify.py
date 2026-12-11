"""Employer notification on new on-site applications."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from employer_apply_notify import (  # noqa: E402
    employer_dashboard_application_url,
    notify_employer_new_application,
    should_notify_employer,
)
from email_notifier import employer_cv_email_html  # noqa: E402


class ShouldNotifyTests(unittest.TestCase):
    def test_skip_external_apply_url(self):
        self.assertFalse(should_notify_employer({'apply_url': 'https://x.com', 'employer_id': 1}))

    def test_skip_no_employer(self):
        self.assertFalse(should_notify_employer({'apply_url': None, 'employer_id': None}))

    def test_notify_direct_employer_job(self):
        self.assertTrue(should_notify_employer({'apply_url': '', 'employer_id': 5}))


class CvNoteTests(unittest.TestCase):
    def test_link_preferred(self):
        html = employer_cv_email_html('https://cv.example/a.pdf', True)
        self.assertIn('https://cv.example/a.pdf', html)

    def test_resume_text_without_link(self):
        html = employer_cv_email_html(None, True)
        self.assertIn('dashboard', html.lower())


class NotifyEmployerTests(unittest.TestCase):
    def test_dashboard_url(self):
        url = employer_dashboard_application_url(99)
        self.assertIn('application_id=99', url)
        self.assertIn('/employer/applications', url)

    @mock.patch('email_notifier.send_employer_new_application', return_value={'success': False, 'error': 'SMTP down'})
    def test_smtp_failure_does_not_raise(self, _send):
        import tempfile
        import db_schema
        from db import connect

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 't.db')
            db_schema.init_db(path)
            con = connect(path)
            import datetime
            now = datetime.datetime.now().isoformat()
            con.execute("INSERT INTO users (name, email, role) VALUES ('Boss', 'boss@co.com', 'employer')")
            con.execute("INSERT INTO users (name, email, role) VALUES ('Sam', 'sam@test.com', 'user')")
            emp_id = con.execute("SELECT id FROM users WHERE email='boss@co.com'").fetchone()[0]
            seeker_id = con.execute("SELECT id FROM users WHERE email='sam@test.com'").fetchone()[0]
            con.execute(
                "INSERT INTO jobs (title, company, employer_id, is_active, created_at) VALUES ('Dev', 'Co', ?, 1, ?)",
                (emp_id, now),
            )
            job_id = con.execute('SELECT id FROM jobs').fetchone()[0]
            con.execute(
                "INSERT INTO applications (id, job_id, user_id, status) VALUES (7, ?, ?, 'pending')",
                (job_id, seeker_id),
            )
            job = {
                'title': 'Dev',
                'company': 'Co',
                'employer_id': emp_id,
                'apply_url': None,
            }
            notify_employer_new_application(
                con,
                job=job,
                application_id=7,
                applicant={'name': 'Sam', 'email': 'sam@test.com', 'cv_link': None, 'resume_text': 'x'},
            )
            n = con.execute('SELECT COUNT(*) FROM notifications').fetchone()[0]
            self.assertEqual(n, 1)
            con.close()

    @mock.patch('email_notifier.send_employer_new_application')
    def test_skips_external_job(self, send):
        import sqlite3

        con = sqlite3.connect(':memory:')
        job = {'title': 'S', 'company': 'C', 'employer_id': 1, 'apply_url': 'https://ext.com'}
        notify_employer_new_application(con, job=job, application_id=1, applicant={'name': 'A', 'email': 'a@b.c'})
        send.assert_not_called()


if __name__ == '__main__':
    unittest.main()