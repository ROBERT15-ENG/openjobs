"""Tests for the SQLite path helper and connection pragmas."""
import os
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api'))

from db import connect, resolve_sqlite_path  # noqa: E402


class ResolveSqlitePathTests(unittest.TestCase):
    def test_sqlite_path_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'custom.db')
            with unittest.mock.patch.dict(os.environ, {'SQLITE_PATH': path, 'DATABASE_URL': 'ignored.db'}, clear=False):
                self.assertEqual(resolve_sqlite_path(), os.path.abspath(path))

    def test_database_url_file_path_backward_compat(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'legacy.db')
            env = {k: v for k, v in os.environ.items() if k not in ('SQLITE_PATH', 'DATABASE_URL')}
            env['DATABASE_URL'] = path
            with unittest.mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(resolve_sqlite_path(), os.path.abspath(path))

    def test_postgres_url_raises(self):
        with unittest.mock.patch.dict(os.environ, {'DATABASE_URL': 'postgresql://user:pass@db:5432/openjobs'}, clear=False):
            with self.assertRaises(RuntimeError) as ctx:
                resolve_sqlite_path()
            self.assertIn('SQLite only', str(ctx.exception))


class ConnectTests(unittest.TestCase):
    def test_wal_and_busy_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'test.db')
            conn = connect(path)
            try:
                mode = conn.execute('PRAGMA journal_mode').fetchone()[0]
                self.assertEqual(mode.lower(), 'wal')
                timeout = conn.execute('PRAGMA busy_timeout').fetchone()[0]
                self.assertGreaterEqual(int(timeout), 5000)
            finally:
                conn.close()


if __name__ == '__main__':
    unittest.main()