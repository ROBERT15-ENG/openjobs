"""Pro trial, paywall launch window, and Stripe webhook handling."""
import datetime
import hashlib
import hmac
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from db import connect  # noqa: E402
from db_schema import init_db  # noqa: E402
from pro_subscription import (  # noqa: E402
    handle_stripe_event,
    is_launch_free_period,
    start_pro_trial,
    user_has_pro,
    verify_stripe_signature,
)


class ProGatingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.tmp.close()
        self.db_path = self.tmp.name
        init_db(self.db_path)
        self.con = connect(self.db_path)
        now = datetime.datetime.now().isoformat()
        self.con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed, created_at) "
            "VALUES ('Seeker', 'seeker@test.com', 'x', 'user', 1, ?)",
            (now,),
        )
        self.con.commit()
        self.uid = self.con.execute("SELECT id FROM users WHERE email='seeker@test.com'").fetchone()[0]

    def tearDown(self):
        self.con.close()
        os.unlink(self.db_path)

    def test_launch_free_grants_pro(self):
        with mock.patch.dict(os.environ, {'PRO_PAYWALL_START': '2099-06-01'}, clear=False):
            self.assertTrue(is_launch_free_period())
            user = dict(self.con.execute("SELECT * FROM users WHERE id=?", (self.uid,)).fetchone())
            self.assertTrue(user_has_pro(user))

    def test_trial_expired_denied(self):
        past = (datetime.datetime.now() - datetime.timedelta(days=20)).isoformat()
        end = (datetime.datetime.now() - datetime.timedelta(days=6)).isoformat()
        self.con.execute(
            "UPDATE users SET pro_trial_started_at=?, pro_trial_ends_at=?, pro_status='trialing' WHERE id=?",
            (past, end, self.uid),
        )
        self.con.commit()
        with mock.patch.dict(os.environ, {'PRO_PAYWALL_START': '2000-01-01'}, clear=False):
            user = dict(self.con.execute("SELECT * FROM users WHERE id=?", (self.uid,)).fetchone())
            self.assertFalse(user_has_pro(user))

    def test_start_trial_once(self):
        with mock.patch.dict(os.environ, {'PRO_PAYWALL_START': '2000-01-01'}, clear=False):
            payload, err = start_pro_trial(self.con, self.uid)
            self.assertIsNone(err)
            self.assertTrue(payload['pro_access'])
            _, err2 = start_pro_trial(self.con, self.uid)
            self.assertEqual(err2, 'Trial already used')


class StripeWebhookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.tmp.close()
        self.db_path = self.tmp.name
        init_db(self.db_path)
        self.con = connect(self.db_path)
        self.con.execute(
            "INSERT INTO users (name, email, password_hash, role, email_confirmed, stripe_customer_id, created_at) "
            "VALUES ('S', 's@test.com', 'x', 'user', 1, 'cus_123', ?)",
            (datetime.datetime.now().isoformat(),),
        )
        self.con.commit()

    def tearDown(self):
        self.con.close()
        os.unlink(self.db_path)

    def _sign(self, payload: bytes, secret: str, ts: int) -> str:
        signed = f'{ts}.{payload.decode()}'
        sig = hmac.new(secret.encode(), signed.encode(), hashlib.sha256).hexdigest()
        return f't={ts},v1={sig}'

    def test_verify_and_subscription_update(self):
        secret = 'whsec_test'
        body = json.dumps({
            'type': 'customer.subscription.updated',
            'data': {'object': {
                'id': 'sub_1',
                'customer': 'cus_123',
                'status': 'active',
                'current_period_end': int(datetime.datetime.utcnow().timestamp()) + 3600,
            }},
        }).encode()
        ts = int(datetime.datetime.utcnow().timestamp())
        header = self._sign(body, secret, ts)
        ok = verify_stripe_signature(body, header, secret)
        self.assertTrue(ok['ok'])
        with mock.patch.dict(os.environ, {'STRIPE_WEBHOOK_SECRET': secret}, clear=False):
            res = handle_stripe_event(self.con, json.loads(body))
        self.assertTrue(res.get('handled'))
        row = self.con.execute("SELECT pro_status FROM users WHERE stripe_customer_id='cus_123'").fetchone()
        self.assertEqual(row['pro_status'], 'active')


if __name__ == '__main__':
    unittest.main()