"""Employer email when a seeker submits an on-site application."""
from __future__ import annotations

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


def notify_employer_new_application(db, *, job: dict, application_id: int, applicant: dict) -> None:
    """Email the job owner's account. Never raises; logs SMTP failures."""
    if not should_notify_employer(job):
        return
    employer = db.execute(
        "SELECT name, email FROM users WHERE id = ?",
        (job['employer_id'],),
    ).fetchone()
    if not employer or not employer['email']:
        return

    app_row = db.execute(
        "SELECT cv_link, resume_text FROM applications WHERE id = ?",
        (application_id,),
    ).fetchone()
    cv_link = (app_row['cv_link'] if app_row else None) or applicant.get('cv_link')
    has_resume = bool((app_row['resume_text'] if app_row else None) or applicant.get('resume_text'))

    try:
        from email_notifier import employer_cv_email_html, send_employer_new_application

        result = send_employer_new_application(
            employer['email'],
            employer['name'] or 'Employer',
            applicant.get('name') or 'Applicant',
            applicant.get('email') or '',
            job['title'],
            job['company'],
            employer_dashboard_application_url(application_id),
            employer_cv_email_html(cv_link, has_resume),
        )
        if not result.get('success'):
            print(f"[apply] employer notification failed: {result.get('error')}")
    except Exception as e:
        print(f"[apply] employer notification error: {e}")