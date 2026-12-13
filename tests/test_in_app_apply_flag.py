"""v1 default: in-app apply and resume endpoints return 403."""
import os
import sys
import unittest

# Default v1 — must be set before server import reads the flag.
os.environ["ENABLE_IN_APP_APPLY"] = "false"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from feature_flags import IN_APP_APPLY_DISABLED_MESSAGE, enable_in_app_apply  # noqa: E402


class FeatureFlagDefaultsTests(unittest.TestCase):
    def test_default_off(self):
        self.assertFalse(enable_in_app_apply())


class InAppApplyApiGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["ENABLE_IN_APP_APPLY"] = "false"
        from api.server import app  # noqa: E402

        cls.app = app

    def setUp(self):
        self.client = self.app.test_client()

    def test_public_config_reports_flag(self):
        res = self.client.get("/api/config")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.get_json()["enable_in_app_apply"])

    def test_resume_upload_forbidden(self):
        res = self.client.post(
            "/api/resume/upload",
            headers={"Authorization": "Bearer fake"},
        )
        self.assertEqual(res.status_code, 403)
        self.assertIn("employer", res.get_json()["error"].lower())

    def test_resume_parse_forbidden(self):
        res = self.client.post(
            "/api/resume/parse",
            json={"resume_text": "hello"},
            headers={"Authorization": "Bearer fake"},
        )
        self.assertEqual(res.status_code, 403)

    def test_quick_apply_forbidden(self):
        res = self.client.post(
            "/api/apply/1",
            headers={"Authorization": "Bearer fake"},
        )
        self.assertEqual(res.status_code, 403)
        body = res.get_json()
        self.assertEqual(body["error"], IN_APP_APPLY_DISABLED_MESSAGE)

    def test_jobs_list_still_public(self):
        res = self.client.get("/api/jobs?limit=1")
        self.assertIn(res.status_code, (200, 500))


class TemplateUiGateTests(unittest.TestCase):
    def test_job_template_external_only_helpers(self):
        root = os.path.join(os.path.dirname(__file__), "..", "templates", "job.html")
        with open(root, encoding="utf-8") as f:
            html = f.read()
        self.assertIn("configureApplyCard", html)
        self.assertIn(
            "No direct employer link for this listing — check the employer",
            html,
        )
        self.assertIn("flagsInAppApply", html)

    def test_index_hides_match_when_v1(self):
        root = os.path.join(os.path.dirname(__file__), "..", "templates", "index.html")
        with open(root, encoding="utf-8") as f:
            html = f.read()
        self.assertIn("jobCardApplyHtml", html)
        self.assertIn("flagsInAppApply()", html)


if __name__ == "__main__":
    unittest.main()