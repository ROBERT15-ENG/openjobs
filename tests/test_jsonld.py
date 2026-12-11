"""JSON-LD JobPosting schema tests (legacy + API parity with Next.js)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from seo_utils import job_posting_schema_dict  # noqa: E402


class JsonLdTests(unittest.TestCase):
    def test_core_fields_and_no_street(self):
        job = {
            'id': 7,
            'title': 'Analyst',
            'company': 'Co',
            'location': 'Brisbane, QLD, Australia',
            'description': 'Role desc',
            'work_type': 'full_time',
            'work_arrangement': 'on_site',
            'created_at': '2026-01-15T12:00:00',
            'expires_at': '2026-02-15T00:00:00',
            'salary_min': 90000,
            'salary_max': 110000,
            'salary_currency': 'AUD',
        }
        schema = job_posting_schema_dict(job, 'https://openjobs.com.au/jobs/7')
        self.assertEqual(schema['@type'], 'JobPosting')
        self.assertEqual(schema['datePosted'], '2026-01-15')
        self.assertEqual(schema['validThrough'], '2026-02-15')
        self.assertEqual(schema['employmentType'], 'FULL_TIME')
        self.assertTrue(schema.get('directApply'))
        addr = schema['jobLocation']['address']
        self.assertNotIn('streetAddress', addr)
        self.assertIn('addressLocality', addr)

    def test_direct_apply_false_with_apply_url(self):
        job = {
            'id': 2,
            'title': 'Scraped',
            'company': 'Co',
            'description': 'd',
            'created_at': '2026-01-01',
            'apply_url': 'https://employer.example/listing',
        }
        schema = job_posting_schema_dict(job, 'https://openjobs.com.au/jobs/2')
        self.assertFalse(schema.get('directApply'))

    def test_remote_telecommute(self):
        job = {
            'id': 1,
            'title': 'Remote Dev',
            'company': 'Co',
            'location': 'Sydney, NSW',
            'description': 'x',
            'work_arrangement': 'remote',
            'created_at': '2026-03-01',
        }
        schema = job_posting_schema_dict(job, 'https://openjobs.com.au/jobs/1')
        self.assertEqual(schema.get('jobLocationType'), 'TELECOMMUTE')
        self.assertIn('applicantLocationRequirements', schema)
        blob = json.dumps(schema)
        self.assertIn('JobPosting', blob)


if __name__ == '__main__':
    unittest.main()