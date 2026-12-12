#!/usr/bin/env python3
"""
seo_utils.py — Slug generation, canonical URL helpers, structured data helpers.
"""
import re
from urllib.parse import urljoin

# ── Your canonical base domain (configure once) ──────────────────────────────
SITE_URL = "https://openjobs.com.au"   # ⚠️ change on deploy

# ─────────────────────────────────────────────────────────────────────────────
# 1. SLUG GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def make_job_slug(title: str, job_id: int) -> str:
    """
    Canonical slug for a job posting.
    Format: {lowercase-hyphenated-title}-{id}
    e.g. "Senior Python Engineer-1234"

    Rules:
    - lowercase only
    - spaces → hyphens
    - strip characters not alphanumeric or hyphen
    - append ID at end to guarantee uniqueness
    """
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    return f"{slug}-{job_id}"


def parse_job_slug(slug: str):
    """
    Inverse of make_job_slug.
    Returns (title_slug, job_id) or (None, None) if invalid.
    'senior-python-engineer-1234' → ('senior-python-engineer', 1234)
    """
    parts = slug.rsplit('-', 1)
    if len(parts) != 2:
        return None, None
    title_slug, id_part = parts
    try:
        return title_slug, int(id_part)
    except ValueError:
        return None, None


# ─────────────────────────────────────────────────────────────────────────────
# 2. CANONICAL URL HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def canonical_url(path: str) -> str:
    """Return fully-qualified canonical URL for a given path."""
    return urljoin(SITE_URL, path.lstrip('/'))


def job_canonical_url(job_id: int, title: str) -> str:
    """Canonical URL for a job listing page."""
    slug = make_job_slug(title, job_id)
    return canonical_url(f"/jobs/{slug}")


# ─────────────────────────────────────────────────────────────────────────────
# 3. STRUCTURED DATA HELPERS (JSON-LD for Google)
# ─────────────────────────────────────────────────────────────────────────────

_EMPLOYMENT_MAP = {
    "full_time": "FULL_TIME",
    "part_time": "PART_TIME",
    "contract": "CONTRACTOR",
    "internship": "INTERN",
    "temporary": "TEMPORARY",
}


def _parse_job_location_for_schema(location: str | None) -> dict:
    """City/region/country only — never a street address (Google for Jobs)."""
    import os
    import sys

    _api_dir = os.path.join(os.path.dirname(__file__), "api")
    if _api_dir not in sys.path:
        sys.path.insert(0, _api_dir)
    from job_utils import public_job_location

    raw = public_job_location(location) or ""
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    addr = {"@type": "PostalAddress", "addressCountry": "AU"}
    if "kenya" in raw.lower() or "nairobi" in raw.lower():
        addr["addressCountry"] = "KE"
    if len(parts) >= 1:
        addr["addressLocality"] = parts[0]
    if len(parts) >= 2:
        addr["addressRegion"] = parts[1]
    if len(parts) >= 3 and parts[-1].lower() not in ("au", "australia", "ke", "kenya"):
        addr["addressCountry"] = (
            parts[-1][:2].upper() if len(parts[-1]) == 2 else addr["addressCountry"]
        )
    return {"@type": "Place", "address": addr}


def _schema_direct_apply(job: dict) -> bool:
    from feature_flags import enable_in_app_apply

    if not enable_in_app_apply():
        return False
    return not bool((job.get("apply_url") or "").strip())


def job_posting_schema_dict(job: dict, canonical: str) -> dict:
    """Plain dict for JobPosting JSON-LD (schema.org)."""
    wt = (job.get("work_type") or job.get("job_type") or "full_time").lower()
    employment = _EMPLOYMENT_MAP.get(wt, "FULL_TIME")
    arrangement = (job.get("work_arrangement") or "").lower()

    schema = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": job.get("title", ""),
        "identifier": {
            "@type": "PropertyValue",
            "name": "OpenJobs",
            "value": str(job.get("id", "")),
        },
        "datePosted": (job.get("created_at") or "")[:10],
        "validThrough": (job.get("expires_at") or "")[:10] or None,
        "employmentType": employment,
        "hiringOrganization": {
            "@type": "Organization",
            "name": job.get("company", ""),
        },
        "description": (job.get("description") or "")[:5000],
        "url": canonical,
        "directApply": _schema_direct_apply(job),
    }

    if arrangement == "remote":
        schema["jobLocationType"] = "TELECOMMUTE"
        schema["applicantLocationRequirements"] = {
            "@type": "Country",
            "name": "Australia",
        }
        if job.get("location"):
            schema["jobLocation"] = _parse_job_location_for_schema(job.get("location"))
    else:
        schema["jobLocation"] = _parse_job_location_for_schema(job.get("location"))

    smin, smax = job.get("salary_min"), job.get("salary_max")
    if smin or smax:
        value = {"@type": "QuantitativeValue", "unitText": "YEAR"}
        if smin:
            value["minValue"] = smin
        if smax:
            value["maxValue"] = smax
        schema["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": job.get("salary_currency") or "AUD",
            "value": value,
        }

    return {k: v for k, v in schema.items() if v is not None}


def job_listing_jsonld(job: dict, canonical: str) -> str:
    """
    Return a <script type="application/ld+json"> string for a single JobPosting.
    Include in <head> of job.html template.
    """
    import json

    schema = job_posting_schema_dict(job, canonical)
    return f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'


def breadcrumbs_jsonld(items: list[dict]) -> str:
    """
    items = list of {"name": "Jobs", "url": "/jobs"}, ...
    Returns JSON-LD BreadcrumbList script tag.
    """
    import json
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": item["name"],
                "item": canonical_url(item["url"])
            }
            for i, item in enumerate(items)
        ]
    }
    return f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'


# ─────────────────────────────────────────────────────────────────────────────
# 4. NOINDEX HELPERS (for internal/personalized pages)
# ─────────────────────────────────────────────────────────────────────────────

# Routes that should NEVER be indexed — add to templates via meta tag
NOINDEX_ROUTES = {
    '/user', '/employer', '/admin',
    '/login', '/register', '/forgot-password',
    '/reset-password.html',
    '/api/',   # API endpoints have no business in search results
}

def should_noindex(path: str) -> bool:
    """Return True if this route should get <meta name="robots" content="noindex">."""
    path = path.rstrip('/')
    for noindex_path in NOINDEX_ROUTES:
        if path == noindex_path.rstrip('/') or path.startswith(noindex_path.rstrip('/')):
            return True
    return False
