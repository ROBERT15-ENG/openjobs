"""Tests for saved-search alert matching."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from job_alert_matching import filter_jobs_for_alert, job_matches_alert  # noqa: E402


class JobAlertMatchingTests(unittest.TestCase):
    def test_keywords_and_visa(self):
        alert = {'keywords': 'python', 'visa_sponsorship': 'yes'}
        job_yes = {
            'is_active': 1,
            'title': 'Python Developer',
            'company': 'X',
            'description': 'django',
            'location': 'Sydney',
            'category': 'Technology',
            'visa_sponsorship': 'yes',
        }
        job_no_visa = {**job_yes, 'visa_sponsorship': 'no'}
        self.assertTrue(job_matches_alert(alert, job_yes))
        self.assertFalse(job_matches_alert(alert, job_no_visa))

    def test_location_category_filters(self):
        alert = {'location': 'melbourne', 'category': 'engineering'}
        job = {
            'is_active': 1,
            'title': 'Civil Engineer',
            'company': 'BuildCo',
            'description': '',
            'location': 'Melbourne, VIC',
            'category': 'Engineering',
            'visa_sponsorship': 'unknown',
        }
        self.assertTrue(job_matches_alert(alert, job))
        self.assertEqual(filter_jobs_for_alert(alert, [job]), [job])


if __name__ == '__main__':
    unittest.main()