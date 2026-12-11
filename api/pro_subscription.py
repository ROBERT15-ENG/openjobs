"""OpenJobs Pro: trial, paywall launch window, and Stripe subscription state."""
from __future__ import annotations

import datetime
import hashlib
import hmac
import json
import os
import time
from typing import Any

TRIAL_DAYS = 14
PRO_STATUSES = frozenset({'none', 'trialing', 'active', 'past_due', 'canceled'})


def _parse_iso(raw: str | None) -> datetime.datetime | None:
    if not raw or not str(raw).strip():
        return None
    s = str(raw).strip().replace('Z', '+00:00')
    try:
        return datetime.datetime.fromisoformat(s)
    except ValueError:
        try:
            return datetime.datetime.strptime(s[:10], '%Y-%m-%d')
        except ValueError:
            return None


def pro_paywall_start() -> datetime.date | None:
    raw = (os.environ.get('PRO_PAYWALL_START') or '').strip()
    if not raw:
        return None
    dt = _parse_iso(raw)
    return dt.date() if dt else None


def is_launch_free_period(now: datetime.datetime | None = None) -> bool:
    """Before PRO_PAYWALL_START everyone has Pro (launch window)."""
    start = pro_paywall_start()
    if start is None:
        return True
    now = now or datetime.datetime.now()
    return now.date() < start


def stripe_pro_configured() -> bool:
    return bool(
        os.environ.get('STRIPE_SECRET_KEY')
        and os.environ.get('STRIPE_PRICE_ID_PRO_MONTHLY')
    )


def pro_price_label() -> str:
    return os.environ.get('NEXT_PUBLIC_PRO_PRICE_LABEL', 'A$9.99/month')


def payments_mode() -> str:
    if is_launch_free_period():
        return 'launch_free'
    if stripe_pro_configured():
        return 'live'
    return 'coming_soon'


def _period_active(user: dict, now: datetime.datetime) -> bool:
    status = (user.get('pro_status') or 'none').lower()
    if status not in PRO_STATUSES - {'none'}:
        end = _parse_iso(user.get('pro_current_period_end')) or _parse_iso(user.get('pro_trial_ends_at'))
        if end and end >= now:
            return status in ('active', 'trialing', 'past_due', 'canceled')
    trial_end = _parse_iso(user.get('pro_trial_ends_at'))
    if trial_end and trial_end >= now:
        return True
    return False


def user_has_pro(user: dict | None, now: datetime.datetime | None = None) -> bool:
    now = now or datetime.datetime.now()
    if is_launch_free_period(now):
        return True
    if not user:
        return False
    if user.get('role') == 'admin':
        return True
    return _period_active(user, now)


def pro_days_left(user: dict, now: datetime.datetime | None = None) -> int | None:
    now = now or datetime.datetime.now()
    if is_launch_free_period(now):
        return None
    end = _parse_iso(user.get('pro_trial_ends_at')) or _parse_iso(user.get('pro_current_period_end'))
    if not end or end < now:
        return 0 if user.get('pro_trial_started_at') else None
    return max(0, (end.date() - now.date()).days)


def pro_public_config() -> dict[str, Any]:
    start = pro_paywall_start()
    return {
        'launch_free': is_launch_free_period(),
        'paywall_start': start.isoformat() if start else None,
        'stripe_configured': stripe_pro_configured(),
        'payments_mode': payments_mode(),
        'price_label': pro_price_label(),
        'trial_days': TRIAL_DAYS,
    }


def pro_user_payload(user: dict, now: datetime.datetime | None = None) -> dict[str, Any]:
    now = now or datetime.datetime.now()
    return {
        **pro_public_config(),
        'pro_access': user_has_pro(user, now),
        'pro_status': (user.get('pro_status') or 'none'),
        'pro_trial_started_at': user.get('pro_trial_started_at'),
        'pro_trial_ends_at': user.get('pro_trial_ends_at'),
        'pro_current_period_end': user.get('pro_current_period_end'),
        'pro_days_left': pro_days_left(user, now),
        'pro_trial_used': bool(user.get('pro_trial_started_at')),
    }


def start_pro_trial(db, user_id: int) -> tuple[dict, str | None]:
    """Start a one-time 14-day Pro trial for a job seeker. Returns (payload, error)."""
    if is_launch_free_period():
        row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return {}, 'User not found'
        return pro_user_payload(dict(row)), None

    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        return {}, 'User not found'
    user = dict(row)
    if user.get('role') not in ('user',):
        return {}, 'Pro trial is for job seekers only'
    if user.get('pro_trial_started_at'):
        return pro_user_payload(user), 'Trial already used'

    now = datetime.datetime.now()
    ends = now + datetime.timedelta(days=TRIAL_DAYS)
    db.execute(
        """UPDATE users SET pro_trial_started_at = ?, pro_trial_ends_at = ?,
           pro_status = 'trialing', pro_trial_reminder_2d_sent = 0,
           pro_trial_expired_email_sent = 0
           WHERE id = ?""",
        (now.isoformat(), ends.isoformat(), user_id),
    )
    db.commit()
    updated = dict(db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
    return pro_user_payload(updated), None


def maybe_start_trial_on_register(db, user_id: int, role: str) -> None:
    """Optional auto-start at signup (same rules as manual start)."""
    if role != 'user' or is_launch_free_period():
        return
    row = db.execute(
        "SELECT pro_trial_started_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row and row['pro_trial_started_at']:
        return
    start_pro_trial(db, user_id)


def verify_stripe_signature(payload: bytes, sig_header: str, secret: str, tolerance: int = 300) -> dict:
    if not secret:
        return {'ok': False, 'error': 'Webhook secret not configured'}
    try:
        parts = {}
        for item in sig_header.split(','):
            k, _, v = item.partition('=')
            parts.setdefault(k.strip(), []).append(v.strip())
        timestamp = parts.get('t', [None])[0]
        v1_sigs = parts.get('v1', [])
        if not timestamp or not v1_sigs:
            return {'ok': False, 'error': 'Invalid signature header'}
        ts = int(timestamp)
        if abs(time.time() - ts) > tolerance:
            return {'ok': False, 'error': 'Timestamp outside tolerance'}
        signed = f'{timestamp}.{payload.decode("utf-8")}'
        expected = hmac.new(secret.encode(), signed.encode(), hashlib.sha256).hexdigest()
        if not any(hmac.compare_digest(expected, s) for s in v1_sigs):
            return {'ok': False, 'error': 'Signature mismatch'}
        return {'ok': True}
    except Exception as e:
        return {'ok': False, 'error': str(e)}


def map_stripe_subscription(sub: dict) -> tuple[str, str | None]:
    status = (sub.get('status') or 'none').lower()
    if status not in PRO_STATUSES:
        if status in ('incomplete', 'incomplete_expired', 'unpaid'):
            status = 'past_due'
        elif status == 'paused':
            status = 'canceled'
        else:
            status = 'none'
    period_end = sub.get('current_period_end')
    end_iso = None
    if period_end:
        end_iso = datetime.datetime.utcfromtimestamp(int(period_end)).isoformat()
    return status, end_iso


def apply_subscription_to_user(db, customer_id: str, sub: dict) -> int | None:
    row = db.execute(
        "SELECT id FROM users WHERE stripe_customer_id = ?", (customer_id,)
    ).fetchone()
    if not row:
        meta = sub.get('metadata') or {}
        uid = meta.get('openjobs_user_id')
        if uid:
            row = db.execute("SELECT id FROM users WHERE id = ?", (int(uid),)).fetchone()
    if not row:
        return None
    status, end_iso = map_stripe_subscription(sub)
    db.execute(
        """UPDATE users SET pro_status = ?, pro_current_period_end = ?,
           stripe_subscription_id = ? WHERE id = ?""",
        (status, end_iso, sub.get('id'), row['id']),
    )
    db.commit()
    return row['id']


def handle_stripe_event(db, event: dict) -> dict:
    etype = event.get('type', '')
    obj = (event.get('data') or {}).get('object') or {}
    customer_id = obj.get('customer')
    if etype.startswith('customer.subscription.'):
        if not customer_id:
            return {'handled': False, 'reason': 'no customer'}
        uid = apply_subscription_to_user(db, customer_id, obj)
        return {'handled': True, 'user_id': uid, 'type': etype}
    if etype == 'checkout.session.completed':
        sub_id = obj.get('subscription')
        cust = obj.get('customer')
        meta = obj.get('metadata') or {}
        uid = meta.get('openjobs_user_id')
        if uid and cust:
            db.execute(
                "UPDATE users SET stripe_customer_id = ? WHERE id = ?",
                (cust, int(uid)),
            )
            db.commit()
        if sub_id and cust:
            import requests
            key = os.environ.get('STRIPE_SECRET_KEY', '')
            if key:
                resp = requests.get(
                    f'https://api.stripe.com/v1/subscriptions/{sub_id}',
                    auth=(key, ''),
                    timeout=15,
                )
                if resp.ok:
                    apply_subscription_to_user(db, cust, resp.json())
        return {'handled': True, 'type': etype}
    return {'handled': False, 'type': etype}