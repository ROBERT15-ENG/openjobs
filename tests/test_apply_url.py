"""apply_url validation, description parsing, and backfill."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from job_utils import (  # noqa: E402
    apply_url_from_description,
    backfill_apply_urls,
    validate_apply_url,
)
from db import connect  # noqa: E402
from db_schema import init_db  # noqa: E402
from seo_utils import job_posting_schema_dict  # noqa: E402


class ApplyUrlValidationTests(unittest.TestCase):
    def test_http_https_only(self):
        self.assertEqual(validate_apply_url('https://x.com/a'), 'https://x.com/a')
        with self.assertRaises(ValueError):
            validate_apply_url('ftp://x.com')

    def test_parse_description_footer(self):
        desc = "Great role.\n\nApply on the employer site: https://co.example/job/9"
        self.assertEqual(apply_url_from_description(desc), 'https://co.example/job/9')
        self.assertIn('Apply on the employer site', desc)


class BackfillTests(unittest.TestCase):
    def test_backfill_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 't.db')
            init_db(path)
            con = connect(path)
            con.execute(
                """INSERT INTO jobs (title, company, description)
                   VALUES (?, ?, ?)""",
                (
                    'Scraped',
                    'Co',
                    'Summary\nApply on the employer site: https://employer.test/apply',
                ),
            )
            con.commit()
            n1 = backfill_apply_urls(con)
            con.commit()
            n2 = backfill_apply_urls(con)
            self.assertEqual(n1, 1)
            self.assertEqual(n2, 0)
            url = con.execute('SELECT apply_url FROM jobs').fetchone()[0]
            self.assertEqual(url, 'https://employer.test/apply')
            con.close()


class JsonLdDirectApplyTests(unittest.TestCase):
    def test_external_direct_apply_false(self):
        job = {
            'id': 1,
            'title': 'T',
            'company': 'C',
            'description': 'd',
            'created_at': '2026-01-01',
            'apply_url': 'https://ext.com/1',
        }
        schema = job_posting_schema_dict(job, 'https://openjobs.com.au/jobs/1')
        self.assertFalse(schema['directApply'])


if __name__ == '__main__':
    unittest.main()