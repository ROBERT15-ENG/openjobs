"""AI matching opt-out, CV upload without Ollama, and data minimisation."""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_ROOT, 'api'))
sys.path.insert(0, _ROOT)


class AiMatchingComplianceTests(unittest.TestCase):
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

    def _register_and_token(self, email='ai@example.com'):
        reg = self.client.post(
            '/api/auth/register',
            json={
                'name': 'AI User',
                'email': email,
                'password': 'Secret1a',
                'role': 'user',
                'terms_accepted': True,
            },
        )
        self.assertEqual(reg.status_code, 201)
        return json.loads(reg.data)['token']

    def _minimal_pdf(self) -> io.BytesIO:
        content = b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n'
        content += b'Nationality: Kenyan\nDOB: 01/01/1990\nAddress: 10 Sample St Nairobi\n'
        content += b'Skills: Python, JavaScript, Django\n'
        return io.BytesIO(content)

    @mock.patch('ai_matcher.parse_resume')
    @mock.patch('server._verify_file_magic', return_value=True)
    @mock.patch('server.extract_resume_text')
    def test_upload_without_ai_consent_skips_ollama_thread(self, extract, _magic, parse_resume):
        extract.return_value = (
            'Nationality: Kenyan\nDOB: 01/01/1990\n'
            'Address: 10 Sample St\nSkills: Python, JavaScript\n'
        )
        token = self._register_and_token('noupload1@example.com')
        headers = {'Authorization': f'Bearer {token}'}
        data = {'file': (self._minimal_pdf(), 'cv.pdf')}
        res = self.client.post(
            '/api/resume/upload',
            data=data,
            headers=headers,
            content_type='multipart/form-data',
        )
        self.assertEqual(res.status_code, 201)
        body = json.loads(res.data)
        self.assertFalse(body.get('ai_processing_used'))
        parse_resume.assert_not_called()
        self.assertIn('nationality', body.get('suggested_profile_fields', {}))
        db_path = os.environ['SQLITE_PATH']
        import sqlite3
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT nationality, dob, address FROM users WHERE email = ?",
            ('noupload1@example.com',),
        ).fetchone()
        con.close()
        self.assertIsNone(row['nationality'])
        self.assertIsNone(row['dob'])
        self.assertIsNone(row['address'])

    @mock.patch('semantic_matcher._query_ollama', return_value='')
    def test_recommendations_respect_ai_opt_out(self, _ollama):
        token = self._register_and_token('optout@example.com')
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        self.client.patch(
            '/api/account/privacy',
            headers=headers,
            json={'ai_matching_enabled': False},
        )
        db_path = os.environ['SQLITE_PATH']
        import sqlite3
        con = sqlite3.connect(db_path)
        uid = con.execute(
            "SELECT id FROM users WHERE email = ?", ('optout@example.com',)
        ).fetchone()[0]
        con.execute(
            "UPDATE users SET resume_text = ?, skills = ? WHERE id = ?",
            ('Python JavaScript Django developer', 'Python,JavaScript', uid),
        )
        con.execute(
            "INSERT INTO jobs (title, company, location, skills, description, is_active) "
            "VALUES ('Dev', 'Co', 'Remote', 'Python, JavaScript', 'Need Python', 1)"
        )
        con.commit()
        con.close()

        res = self.client.get('/api/recommendations', headers=headers)
        self.assertEqual(res.status_code, 200)
        body = json.loads(res.data)
        self.assertFalse(body.get('ai_matching_enabled'))
        _ollama.assert_not_called()

    def test_confirm_extracted_fields(self):
        token = self._register_and_token('confirm@example.com')
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        res = self.client.patch(
            '/api/resume/confirm-extracted-fields',
            headers=headers,
            json={'confirm': True, 'nationality': 'Kenyan'},
        )
        self.assertEqual(res.status_code, 200)
        import sqlite3
        con = sqlite3.connect(os.environ['SQLITE_PATH'])
        row = con.execute(
            "SELECT nationality FROM users WHERE email = ?", ('confirm@example.com',)
        ).fetchone()
        con.close()
        self.assertEqual(row[0], 'Kenyan')


if __name__ == '__main__':
    unittest.main()