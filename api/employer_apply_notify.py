"""Employer email + in-app notifications for new on-site applications."""
from __future__ import annotations

import datetime
import os

WEB_APP_URL = os.environ.get(
    'WEB_APP_URL',
    os.environ.get('NEXT_PUBLIC_SITE_URL', os.environ.get('APP_URL', 'http://localhost:5700')),
)


def should_notify_employer(job: dict) -> bool:
    """On-site OpenJobs applications only (not external apply_url listings)."""
    if (job.get('apply_url') or '').strip():
        return False
    return job.get('employer_id') is not None


def employer_dashboard_application_url(application_id: int) -> str:
    base = WEB_APP_URL.rstrip('/')
    return f"{base}/employer/applications?application_id={application_id}"


def create_employer_application_notification(
    db,
    *,
    employer_id: int,
    application_id: int,
    job: dict,
    applicant_name: str,
) -> None:
    """Persist an in-app notification for the employer dashboard."""
    now = datetime.datetime.now().isoformat()
    link = employer_dashboard_application_url(application_id)
    title = f"New application: {job['title']}"
    body = f"{applicant_name} applied for {job['title']} at {job['company']}."
    db.execute(
        """INSERT INTO notifications (
            user_id, kind, title, body, link_url, application_id, created_at
        ) VALUES (?, 'application', ?, ?, ?, ?, ?)""",
        (employer_id, title, body, link, application_id, now),
    )
    db.commit()


def notify_employer_new_application(db, *, job: dict, application_id: int, applicant: dict) -> None:
    """In-app notification + email. Never raises; logs failures."""
    if not should_notify_employer(job):
        return
    employer = db.execute(
        "SELECT name, email FROM users WHERE id = ?",
        (job['employer_id'],),
    ).fetchone()
    if not employer:
        return

    applicant_name = applicant.get('name') or 'Applicant'

    try:
        create_employer_application_notification(
            db,
            employer_id=job['employer_id'],
            application_id=application_id,
            job=job,
            applicant_name=applicant_name,
        )
    except Exception as e:
        print(f"[apply] in-app notification error: {e}")

    if not employer['email']:
        return

    app_row = db.execute(
        "SELECT cv_link, resume_text FROM applications WHERE id = ?",
        (application_id,),
    ).fetchone()
    cv_link = (app_row['cv_link'] if app_row else None) or applicant.get('cv_link')
    has_resume = bool((app_row['resume_text'] if app_row else None) or applicant.get('resume_text'))

    try:
        from email_notifier import employer_cv_email_html, send_employer_new_application

        dashboard_url = employer_dashboard_application_url(application_id)
        result = send_employer_new_application(
            employer['email'],
            employer['name'] or 'Employer',
            applicant_name,
            applicant.get('email') or '',
            job['title'],
            job['company'],
            dashboard_url,
            employer_cv_email_html(cv_link, has_resume),
        )
        if not result.get('success'):
            print(f"[apply] employer notification failed: {result.get('error')}")
    except Exception as e:
        print(f"[apply] employer notification error: {e}")

    try:
        from notification_channels import queue_sms_or_whatsapp

        emp_phone = db.execute(
            "SELECT phone FROM users WHERE id = ?",
            (job['employer_id'],),
        ).fetchone()
        phone = emp_phone['phone'] if emp_phone else None
        queue_sms_or_whatsapp(
            phone,
            f"New application: {applicant_name} for {job['title']}",
            channel="sms",
        )
    except Exception as e:
        print(f"[apply] optional SMS hook error: {e}")