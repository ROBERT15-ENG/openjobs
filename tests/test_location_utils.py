import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from location_utils import sanitize_public_location  # noqa: E402


class LocationSanitizeTests(unittest.TestCase):
    def test_strips_street_prefix(self):
        loc = "123 George Street, Sydney, NSW, Australia"
        self.assertEqual(sanitize_public_location(loc), "Sydney, NSW, Australia")

    def test_keeps_city_state_country(self):
        loc = "Melbourne, VIC, Australia"
        self.assertEqual(sanitize_public_location(loc), loc)

    def test_none_passthrough(self):
        self.assertIsNone(sanitize_public_location(None))


if __name__ == "__main__":
    unittest.main()