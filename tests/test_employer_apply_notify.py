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
        import sqlite3

        con = sqlite3.connect(':memory:')
        con.row_factory = sqlite3.Row
        con.execute('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)')
        con.execute('CREATE TABLE applications (id INTEGER PRIMARY KEY, cv_link TEXT, resume_text TEXT)')
        con.execute("INSERT INTO users VALUES (1, 'Boss', 'boss@co.com')")
        con.execute("INSERT INTO applications VALUES (7, NULL, 'resume body')")
        job = {
            'title': 'Dev',
            'company': 'Co',
            'employer_id': 1,
            'apply_url': None,
        }
        notify_employer_new_application(
            con,
            job=job,
            application_id=7,
            applicant={'name': 'Sam', 'email': 'sam@test.com', 'cv_link': None, 'resume_text': 'x'},
        )

    @mock.patch('email_notifier.send_employer_new_application')
    def test_skips_external_job(self, send):
        import sqlite3

        con = sqlite3.connect(':memory:')
        job = {'title': 'S', 'company': 'C', 'employer_id': 1, 'apply_url': 'https://ext.com'}
        notify_employer_new_application(con, job=job, application_id=1, applicant={'name': 'A', 'email': 'a@b.c'})
        send.assert_not_called()


if __name__ == '__main__':
    unittest.main()