"""Employer hiring stages — mapped to applications.status."""
from __future__ import annotations

EMPLOYER_STAGES = [
    'pending',
    'reviewing',
    'shortlisted',
    'interview',
    'offer',
    'hired',
    'rejected',
]

STAGE_LABELS = {
    'pending': 'New',
    'reviewing': 'Reviewing',
    'shortlisted': 'Shortlisted',
    'interview': 'Interview',
    'offer': 'Offer',
    'hired': 'Hired',
    'rejected': 'Rejected',
    'withdrawn': 'Withdrawn',
}

# Legacy values stored before this PR
_LEGACY_MAP = {
    'applied': 'pending',
    'new': 'pending',
    'screening': 'reviewing',
}

APPLICATION_STATUSES = EMPLOYER_STAGES + ['withdrawn', 'applied', 'screening']


def normalize_stage(status: str | None) -> str:
    s = (status or 'pending').strip().lower()
    if s in _LEGACY_MAP:
        return _LEGACY_MAP[s]
    if s in EMPLOYER_STAGES:
        return s
    if s == 'withdrawn':
        return 'withdrawn'
    return 'pending'


def stage_label(status: str | None) -> str:
    return STAGE_LABELS.get(normalize_stage(status), normalize_stage(status).title())