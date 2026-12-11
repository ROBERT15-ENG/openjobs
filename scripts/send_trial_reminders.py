#!/usr/bin/env python3
"""Cron: Pro trial ending (2 days before) and expired emails."""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'api'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from db import connect, resolve_sqlite_path  # noqa: E402
from pro_subscription import is_launch_free_period  # noqa: E402
import email_notifier  # noqa: E402


def main() -> int:
    if is_launch_free_period():
        print('[trial_reminders] launch free period — skip')
        return 0
    path = resolve_sqlite_path()
    con = connect(path)
    try:
        now = datetime.datetime.now()
        in_two = (now + datetime.timedelta(days=2)).date()
        today = now.date()
        rows = con.execute(
            """SELECT id, email, name, pro_trial_ends_at,
                      pro_trial_reminder_2d_sent, pro_trial_expired_email_sent
               FROM users
               WHERE role = 'user' AND pro_trial_started_at IS NOT NULL"""
        ).fetchall()
        sent_2d = sent_exp = 0
        web = os.environ.get('WEB_APP_URL', os.environ.get('NEXT_PUBLIC_SITE_URL', ''))
        for row in rows:
            end = row['pro_trial_ends_at']
            if not end:
                continue
            end_dt = datetime.datetime.fromisoformat(end.replace('Z', '+00:00'))
            end_date = end_dt.date()
            if end_date == in_two and not row['pro_trial_reminder_2d_sent']:
                html = f"""
                <html><body style="font-family:Arial,sans-serif;background:#0f0f0f;color:#fff;padding:20px;">
                <div style="max-width:560px;margin:0 auto;">
                  <h1 style="color:#00d4ff;">Your OpenJobs Pro trial ends in 2 days</h1>
                  <p>Hi {row['name'] or 'there'}, your free Pro trial ends on {end_date.isoformat()}.</p>
                  <p>Subscribe to keep visa sponsorship filters, likelihood scores, and sponsorship-only alerts.</p>
                  {f'<p><a href="{web}/pro" style="color:#00d4ff;">View Pro plans</a></p>' if web else ''}
                </div></body></html>"""
                r = email_notifier.send_email(
                    row['email'], 'OpenJobs Pro trial ending soon', html
                )
                if r.get('success'):
                    con.execute(
                        "UPDATE users SET pro_trial_reminder_2d_sent = 1 WHERE id = ?",
                        (row['id'],),
                    )
                    con.commit()
                    sent_2d += 1
            if end_date < today and not row['pro_trial_expired_email_sent']:
                html = f"""
                <html><body style="font-family:Arial,sans-serif;background:#0f0f0f;color:#fff;padding:20px;">
                <div style="max-width:560px;margin:0 auto;">
                  <h1 style="color:#00d4ff;">Your OpenJobs Pro trial has ended</h1>
                  <p>Hi {row['name'] or 'there'}, your Pro trial expired. Visa filters and sponsorship badges are locked until you subscribe.</p>
                  {f'<p><a href="{web}/pro" style="color:#00d4ff;">Subscribe to Pro</a></p>' if web else ''}
                </div></body></html>"""
                r = email_notifier.send_email(
                    row['email'], 'Your OpenJobs Pro trial has ended', html
                )
                if r.get('success'):
                    con.execute(
                        """UPDATE users SET pro_trial_expired_email_sent = 1,
                           pro_status = CASE WHEN pro_status = 'trialing' THEN 'none' ELSE pro_status END
                           WHERE id = ?""",
                        (row['id'],),
                    )
                    con.commit()
                    sent_exp += 1
        print(f'[trial_reminders] 2d={sent_2d} expired={sent_exp}')
    finally:
        con.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())