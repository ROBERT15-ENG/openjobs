"""Legal consent, export, and deletion flows."""
import json
import os
import sys
import tempfile
import unittest

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
sys.path.insert(0, _ROOT)


class LegalComplianceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._db = os.path.join(cls._tmpdir.name, 'test.db')
        os.environ['SQLITE_PATH'] = cls._db
        os.environ.setdefault('JWT_SECRET', 'test-secret')
        os.environ.setdefault('SECRET_KEY', 'test-secret')
        os.environ.setdefault('FLASK_ENV', 'development')

        from importlib import reload
        import db
        import db_schema
        db_schema.init_db(cls._db)
        reload(db)
        import server as server_mod
        reload(server_mod)
        cls.app = server_mod.app
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def _register(self, email='legal@example.com'):
        return self.client.post(
            '/api/auth/register',
            json={
                'name': 'Legal User',
                'email': email,
                'password': 'Secret1a',
                'role': 'user',
                'terms_accepted': True,
                'marketing_consent': True,
            },
        )

    def test_register_requires_terms(self):
        r = self.client.post(
            '/api/auth/register',
            json={
                'name': 'No Terms',
                'email': 'noterms@example.com',
                'password': 'Secret1a',
                'role': 'user',
            },
        )
        self.assertEqual(r.status_code, 400)

    def test_privacy_patch_ai_matching(self):
        reg = self._register('aipref@example.com')
        token = json.loads(reg.data)['token']
        headers = {'Authorization': f"Bearer {token}", 'Content-Type': 'application/json'}
        patched = self.client.patch(
            '/api/account/privacy',
            headers=headers,
            json={'ai_matching_enabled': False},
        )
        self.assertEqual(patched.status_code, 200)
        body = json.loads(patched.data)
        self.assertFalse(body.get('ai_matching_enabled'))

    def test_export_and_delete_account(self):
        reg = self._register()
        self.assertEqual(reg.status_code, 201)
        body = json.loads(reg.data)
        token = body['token']
        headers = {'Authorization': f"Bearer {token}"}

        export = self.client.get('/api/account/export', headers=headers)
        self.assertEqual(export.status_code, 200)
        payload = json.loads(export.data)
        self.assertEqual(payload['profile']['email'], 'legal@example.com')
        self.assertEqual(payload['profile'].get('marketing_consent'), 1)

        delete = self.client.delete(
            '/api/account',
            headers=headers,
            json={'confirm': True, 'email': 'legal@example.com'},
        )
        self.assertEqual(delete.status_code, 200)

        me = self.client.get('/api/auth/me', headers=headers)
        self.assertEqual(me.status_code, 401)


if __name__ == '__main__':
    unittest.main()