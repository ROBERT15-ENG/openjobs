import os
import sys
import unittest

_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_ROOT, "api"))

from phone_utils import normalize_phone, validate_phone  # noqa: E402
from salary_utils import annualize, format_salary_range  # noqa: E402
from screening_templates import templates_for_country  # noqa: E402


class KenyaLocaleTests(unittest.TestCase):
    def test_ke_phone(self):
        ok, val = validate_phone("0712345678", country="KE")
        self.assertTrue(ok)
        self.assertTrue(val.startswith("+254"))

    def test_kes_monthly_display(self):
        s = format_salary_range(600_000, 960_000, "KES", "monthly")
        self.assertIn("KES", s)
        self.assertIn("/ month", s)
        self.assertIn("50,000", s)

    def test_annualize_monthly(self):
        self.assertEqual(annualize(50000, "monthly"), 600000)

    def test_ke_templates(self):
        t = templates_for_country("KE")
        self.assertGreaterEqual(len(t), 3)
        prompts = " ".join(x["prompt"] for x in t)
        self.assertIn("work permit", prompts.lower())


if __name__ == "__main__":
    unittest.main()