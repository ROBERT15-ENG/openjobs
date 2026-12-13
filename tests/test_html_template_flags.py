"""Template shells inject client flags for v1 external apply."""
import os
import unittest

import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ["ENABLE_IN_APP_APPLY"] = "false"


class TemplateFlagInjectionTests(unittest.TestCase):
    def test_inject_flags_script(self):
        from api.server import _inject_client_flags  # noqa: E402

        html = "<html><head><title>x</title></head><body></body></html>"
        out = _inject_client_flags(html)
        self.assertIn("OPENJOBS_ENABLE_IN_APP_APPLY=false", out)


if __name__ == "__main__":
    unittest.main()