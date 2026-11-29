import os
import sys
import unittest

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))

from application_stages import normalize_stage, stage_label  # noqa: E402
from employer_applications import (  # noqa: E402
    applicant_needs_visa_sponsorship,
    compute_stage_counts,
)


class ApplicationStagesTests(unittest.TestCase):
    def test_legacy_mapping(self):
        self.assertEqual(normalize_stage("applied"), "pending")
        self.assertEqual(normalize_stage("screening"), "reviewing")
        self.assertEqual(stage_label("pending"), "New")

    def test_visa_filter(self):
        self.assertTrue(applicant_needs_visa_sponsorship("needs_sponsorship"))
        self.assertFalse(applicant_needs_visa_sponsorship("citizen"))

    def test_stage_counts(self):
        counts = compute_stage_counts(
            [{"status": "applied"}, {"status": "screening"}, {"status": "hired"}]
        )
        self.assertEqual(counts["pending"], 1)
        self.assertEqual(counts["reviewing"], 1)
        self.assertEqual(counts["hired"], 1)


if __name__ == "__main__":
    unittest.main()