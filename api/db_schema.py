#!/usr/bin/env python3
"""
Database schema for OpenJobs (SQLite).

The schema is declared as data so that the same definition can both create
tables on a fresh database and add any missing columns to an existing one.
`init_db()` is idempotent and is called by server.py at startup; it can also
be run directly:

    python api/db_schema.py [--db path/to/jobs.db] [--admin user@example.com]
"""
import argparse
import os
import sqlite3

from db import connect, resolve_sqlite_path

# table -> ordered list of (column, declaration)
SCHEMA = {
    'users': [
        ('id',                 'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',               'TEXT'),
        ('email',              'TEXT UNIQUE NOT NULL'),
        ('password_hash',      'TEXT'),
        ('role',               "TEXT NOT NULL DEFAULT 'user'"),
        ('plan',               "TEXT DEFAULT 'free'"),
        ('created_at',         'TEXT DEFAULT CURRENT_TIMESTAMP'),
        ('email_confirmed',    'INTEGER NOT NULL DEFAULT 0'),
        ('confirm_token',      'TEXT'),
        ('confirm_expires',    'TEXT'),
        ('reset_token',        'TEXT'),
        ('reset_expires',      'TEXT'),
        ('google_id',          'TEXT'),
        ('skills',             'TEXT'),
        ('phone',              'TEXT'),
        ('company',            'TEXT'),
        ('preferred_location', 'TEXT'),
        ('experience',         'TEXT'),
        ('cv_link',            'TEXT'),
        ('resume_text',        'TEXT'),
        ('calendly_url',       'TEXT'),
        ('kyc_status',         "TEXT DEFAULT 'pending'"),
        ('kyc_doc_type',       'TEXT'),
        ('kyc_doc_number',     'TEXT'),
        ('salutation',         'TEXT'),
        ('dob',                'TEXT'),
        ('nationality',        'TEXT'),
        ('country',            'TEXT'),
        ('employer_country',   "TEXT DEFAULT 'AU'"),
        ('county',             'TEXT'),
        ('address',            'TEXT'),
        ('visa_status',        'TEXT'),
        ('pro_trial_started_at', 'TEXT'),
        ('pro_trial_ends_at',    'TEXT'),
        ('pro_status',           "TEXT DEFAULT 'none'"),
        ('pro_current_period_end', 'TEXT'),
        ('stripe_customer_id',   'TEXT'),
        ('stripe_subscription_id', 'TEXT'),
        ('pro_trial_reminder_2d_sent', 'INTEGER NOT NULL DEFAULT 0'),
        ('pro_trial_expired_email_sent', 'INTEGER NOT NULL DEFAULT 0'),
    ],
    'jobs': [
        ('id',                'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('title',             'TEXT NOT NULL'),
        ('company',           'TEXT NOT NULL'),
        ('location',          'TEXT'),
        ('description',       'TEXT'),
        ('salary',            'TEXT'),
        ('salary_min',        'INTEGER'),
        ('salary_max',        'INTEGER'),
        ('salary_currency',   "TEXT DEFAULT 'AUD'"),
        ('salary_period',     "TEXT DEFAULT 'annual'"),
        ('category',          "TEXT DEFAULT 'General'"),
        ('work_type',         "TEXT DEFAULT 'full_time'"),
        ('work_arrangement',  "TEXT DEFAULT 'remote'"),
        ('skills',            'TEXT'),
        ('search_summary',    'TEXT'),
        ('selling_points',    'TEXT'),
        ('video_url',         'TEXT'),
        ('employer_id',       'INTEGER REFERENCES users(id)'),
        ('is_active',         'INTEGER NOT NULL DEFAULT 1'),
        ('is_featured',       'INTEGER NOT NULL DEFAULT 0'),
        ('company_rating',    'REAL DEFAULT 0'),
        ('view_count',        'INTEGER NOT NULL DEFAULT 0'),
        ('application_count', 'INTEGER NOT NULL DEFAULT 0'),
        ('created_at',        'TEXT DEFAULT CURRENT_TIMESTAMP'),
        ('expires_at',        'TEXT'),
        ('featured_until',    'TEXT'),
        ('featured_payment_ref', 'TEXT'),
        ('visa_sponsorship',  "TEXT DEFAULT 'unknown'"),
        ('apply_url',         'TEXT'),
        ('sponsorship_likelihood', 'INTEGER'),
        ('onshore_only',      'INTEGER NOT NULL DEFAULT 0'),
    ],
    'applications': [
        ('id',           'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('job_id',       'INTEGER NOT NULL REFERENCES jobs(id)'),
        ('user_id',      'INTEGER NOT NULL REFERENCES users(id)'),
        ('status',       "TEXT NOT NULL DEFAULT 'pending'"),
        ('applied_at',   'TEXT DEFAULT CURRENT_TIMESTAMP'),
        ('updated_at',   'TEXT'),
        ('cover_letter', 'TEXT'),
        ('resume_text',  'TEXT'),
        ('cv_link',      'TEXT'),
        ('ats_score',    'REAL'),
        ('notes',        'TEXT'),
        ('employer_notes',   'TEXT'),
        ('employer_rating',  'INTEGER'),
        ('seen_by_employer_at', 'TEXT'),
    ],
    'saved_jobs': [
        ('id',       'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',  'INTEGER NOT NULL REFERENCES users(id)'),
        ('job_id',   'INTEGER NOT NULL REFERENCES jobs(id)'),
        ('saved_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'companies': [
        ('id',          'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',        'TEXT NOT NULL'),
        ('industry',    'TEXT'),
        ('location',    'TEXT'),
        ('website',     'TEXT'),
        ('description', 'TEXT'),
        ('created_at',  'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'company_ratings': [
        ('id',         'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('company',    'TEXT NOT NULL'),
        ('user_id',    'INTEGER NOT NULL REFERENCES users(id)'),
        ('rating',     'REAL NOT NULL'),
        ('created_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'skills_taxonomy': [
        ('id',           'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',         'TEXT UNIQUE NOT NULL'),
        ('aliases',      'TEXT'),
        ('category',     'TEXT'),
        ('demand_score', 'REAL DEFAULT 0'),
    ],
    'job_alerts': [
        ('id',         'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',    'INTEGER NOT NULL REFERENCES users(id)'),
        ('keywords',   'TEXT'),
        ('location',   'TEXT'),
        ('created_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'search_alerts': [
        ('id',                 'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',            'INTEGER REFERENCES users(id)'),
        ('email',              'TEXT NOT NULL'),
        ('keywords',           'TEXT'),
        ('location',           'TEXT'),
        ('category',           'TEXT'),
        ('visa_sponsorship',   'TEXT'),
        ('frequency',          "TEXT NOT NULL DEFAULT 'weekly'"),
        ('status',             "TEXT NOT NULL DEFAULT 'pending'"),
        ('confirm_token',      'TEXT'),
        ('unsubscribe_token',  'TEXT UNIQUE NOT NULL'),
        ('confirmed_at',       'TEXT'),
        ('last_sent_at',       'TEXT'),
        ('created_at',         'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'kyc_documents': [
        ('id',          'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',     'INTEGER NOT NULL REFERENCES users(id)'),
        ('doc_type',    'TEXT NOT NULL'),
        ('doc_number',  'TEXT'),
        ('file_path',   'TEXT'),
        ('uploaded_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
        ('status',      "TEXT DEFAULT 'pending'"),
    ],
    'crm_companies': [
        ('id',         'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('name',       'TEXT NOT NULL'),
        ('industry',   'TEXT'),
        ('status',     'TEXT'),
        ('created_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'crm_contacts': [
        ('id',         'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('company_id', 'INTEGER REFERENCES crm_companies(id)'),
        ('name',       'TEXT'),
        ('email',      'TEXT'),
        ('phone',      'TEXT'),
        ('created_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'crm_pipeline': [
        ('id',         'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('company_id', 'INTEGER REFERENCES crm_companies(id)'),
        ('stage',      'TEXT'),
        ('value',      'REAL'),
        ('created_at', 'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'ai_usage': [
        ('id',          'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('endpoint',    'TEXT'),
        ('tokens_used', 'INTEGER'),
        ('model',       'TEXT'),
        ('created_at',  'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'notifications': [
        ('id',              'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('user_id',         'INTEGER NOT NULL REFERENCES users(id)'),
        ('kind',            "TEXT NOT NULL DEFAULT 'application'"),
        ('title',           'TEXT NOT NULL'),
        ('body',            'TEXT'),
        ('link_url',        'TEXT'),
        ('application_id',  'INTEGER REFERENCES applications(id)'),
        ('read_at',         'TEXT'),
        ('created_at',      'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'job_screening_questions': [
        ('id',          'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('job_id',      'INTEGER NOT NULL REFERENCES jobs(id)'),
        ('sort_order',  'INTEGER NOT NULL DEFAULT 0'),
        ('prompt',      'TEXT NOT NULL'),
        ('kind',        "TEXT NOT NULL DEFAULT 'yes_no'"),
        ('choices',     'TEXT'),
        ('created_at',  'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'application_screening_answers': [
        ('id',              'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('application_id',  'INTEGER NOT NULL REFERENCES applications(id)'),
        ('question_id',     'INTEGER NOT NULL REFERENCES job_screening_questions(id)'),
        ('answer',          'TEXT NOT NULL'),
        ('created_at',      'TEXT DEFAULT CURRENT_TIMESTAMP'),
    ],
    'email_queue': [
        ('id',              'INTEGER PRIMARY KEY AUTOINCREMENT'),
        ('application_id',  'INTEGER NOT NULL REFERENCES applications(id)'),
        ('kind',            'TEXT NOT NULL'),
        ('payload_json',    'TEXT'),
        ('status',          "TEXT NOT NULL DEFAULT 'pending'"),
        ('last_error',      'TEXT'),
        ('created_at',      'TEXT DEFAULT CURRENT_TIMESTAMP'),
        ('sent_at',         'TEXT'),
    ],
}

# Constraints that cannot be expressed as a column declaration.
UNIQUE_INDEXES = [
    ('idx_saved_jobs_user_job',    'saved_jobs',    ['user_id', 'job_id']),
    ('idx_kyc_documents_user_type', 'kyc_documents', ['user_id', 'doc_type']),
    ('idx_company_ratings_unique',  'company_ratings', ['company', 'user_id']),
    ('idx_screening_ans_unique',   'application_screening_answers', ['application_id', 'question_id']),
]

INDEXES = [
    ('idx_jobs_active_created', 'jobs',         ['is_active', 'created_at']),
    ('idx_jobs_visa',           'jobs',         ['visa_sponsorship']),
    ('idx_search_alerts_status','search_alerts',['status', 'frequency']),
    ('idx_jobs_employer',       'jobs',         ['employer_id']),
    ('idx_jobs_employer_active', 'jobs',        ['employer_id', 'is_active']),
    ('idx_applications_job',    'applications', ['job_id']),
    ('idx_applications_user',   'applications', ['user_id']),
    ('idx_applications_job_status', 'applications', ['job_id', 'status']),
    ('idx_applications_job_applied', 'applications', ['job_id', 'applied_at']),
    ('idx_applications_applied', 'applications', ['applied_at']),
    ('idx_notifications_user',  'notifications',  ['user_id', 'read_at']),
    ('idx_screening_job',       'job_screening_questions', ['job_id']),
    ('idx_screening_ans_app',   'application_screening_answers', ['application_id']),
    ('idx_screening_ans_q',     'application_screening_answers', ['question_id', 'answer']),
    ('idx_email_queue_status',  'email_queue',  ['status', 'created_at']),
]


def _create_sql(table, columns):
    cols = ',\n    '.join(f'{name} {decl}' for name, decl in columns)
    return f'CREATE TABLE IF NOT EXISTS {table} (\n    {cols}\n)'


def init_db(db_path):
    """Create missing tables/columns/indexes. Safe to run on every startup."""
    con = connect(db_path)
    try:
        for table, columns in SCHEMA.items():
            con.execute(_create_sql(table, columns))
            existing = {row[1] for row in con.execute(f'PRAGMA table_info({table})')}
            for name, decl in columns:
                if name in existing:
                    continue
                # ALTER TABLE cannot add PRIMARY KEY / UNIQUE constraints; strip them.
                safe_decl = decl.replace('PRIMARY KEY AUTOINCREMENT', '').replace('UNIQUE', '')
                if 'NOT NULL' in safe_decl and 'DEFAULT' not in safe_decl:
                    safe_decl = safe_decl.replace('NOT NULL', '')
                con.execute(f'ALTER TABLE {table} ADD COLUMN {name} {safe_decl.strip()}')
        for idx, table, cols in UNIQUE_INDEXES:
            con.execute(f'CREATE UNIQUE INDEX IF NOT EXISTS {idx} ON {table} ({", ".join(cols)})')
        for idx, table, cols in INDEXES:
            con.execute(f'CREATE INDEX IF NOT EXISTS {idx} ON {table} ({", ".join(cols)})')
        try:
            from job_utils import backfill_apply_urls
            backfill_apply_urls(con)
        except Exception:
            pass
        con.commit()
    finally:
        con.close()


def make_admin(db_path, email):
    """Promote an existing user to the admin role (there is deliberately no self-serve path)."""
    con = connect(db_path)
    try:
        cur = con.execute("UPDATE users SET role = 'admin', email_confirmed = 1 WHERE email = ?", (email,))
        con.commit()
        return cur.rowcount
    finally:
        con.close()


if __name__ == '__main__':
    default_db = resolve_sqlite_path()
    ap = argparse.ArgumentParser(description='Initialise / migrate the OpenJobs SQLite database.')
    ap.add_argument('--db', default=default_db)
    ap.add_argument('--admin', metavar='EMAIL', help='promote this user to admin')
    args = ap.parse_args()
    init_db(args.db)
    print(f'Schema OK: {os.path.abspath(args.db)}')
    if args.admin:
        n = make_admin(args.db, args.admin)
        print(f'Promoted {n} user(s) to admin' if n else f'No user found with email {args.admin}')
