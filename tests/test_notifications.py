"""In-app notifications for employer new applications."""
import os
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
sys.path.insert(0, _ROOT)

from employer_apply_notify import (  # noqa: E402
    create_employer_application_notification,
    notify_employer_new_application,
    should_notify_employer,
)


class NotificationsDbTests(unittest.TestCase):
    def test_create_notification_row(self):
        import datetime
        import db_schema
        from db import connect

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'n.db')
            db_schema.init_db(path)
            con = connect(path)
            now = datetime.datetime.now().isoformat()
            con.execute(
                "INSERT INTO users (name, email, role) VALUES ('Emp', 'e@co.com', 'employer')"
            )
            con.execute(
                "INSERT INTO users (name, email, role) VALUES ('Seeker', 's@x.com', 'user')"
            )
            emp_id = con.execute("SELECT id FROM users WHERE email='e@co.com'").fetchone()[0]
            seeker_id = con.execute("SELECT id FROM users WHERE email='s@x.com'").fetchone()[0]
            con.execute(
                "INSERT INTO jobs (title, company, employer_id, is_active, created_at) VALUES ('Dev', 'Co', ?, 1, ?)",
                (emp_id, now),
            )
            job_id = con.execute('SELECT id FROM jobs').fetchone()[0]
            con.execute(
                "INSERT INTO applications (id, job_id, user_id, status) VALUES (5, ?, ?, 'pending')",
                (job_id, seeker_id),
            )
            con.commit()
            create_employer_application_notification(
                con,
                employer_id=emp_id,
                application_id=5,
                job={'title': 'Dev', 'company': 'Co'},
                applicant_name='Sam',
            )
            row = con.execute(
                "SELECT title, read_at FROM notifications WHERE user_id = 1"
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertIn('Dev', row['title'])
            self.assertIsNone(row['read_at'])
            con.close()

    @mock.patch('email_notifier.send_employer_new_application', return_value={'success': True})
    def test_notify_skips_apply_url(self, _send):
        import datetime
        import db_schema
        from db import connect

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'n.db')
            db_schema.init_db(path)
            con = connect(path)
            now = datetime.datetime.now().isoformat()
            con.execute(
                "INSERT INTO users (id, name, email, role) VALUES (1, 'Emp', 'e@co.com', 'employer')"
            )
            con.execute(
                """INSERT INTO jobs (id, title, company, employer_id, is_active, created_at, apply_url)
                   VALUES (1, 'Dev', 'Co', 1, 1, ?, 'https://ext.com')""",
                (now,),
            )
            con.commit()
            notify_employer_new_application(
                con,
                job={'title': 'Dev', 'company': 'Co', 'employer_id': 1, 'apply_url': 'https://ext.com'},
                application_id=1,
                applicant={'name': 'Sam', 'email': 's@x.com'},
            )
            n = con.execute('SELECT COUNT(*) FROM notifications').fetchone()[0]
            self.assertEqual(n, 0)
            _send.assert_not_called()
            con.close()


if __name__ == '__main__':
    unittest.main()