#!/usr/bin/env python3
"""
seo_utils.py — Slug generation, canonical URL helpers, structured data helpers.
"""
import json
import os
import re
from urllib.parse import urljoin

from job_dates import infer_date_posted
from job_location import parse_job_location


def get_site_url() -> str:
    """Canonical site origin (no trailing slash)."""
    return os.environ.get("APP_URL", "https://openjobs.com.au").rstrip("/")


def canonical_url(path: str) -> str:
    """Return fully-qualified canonical URL for a given path."""
    return urljoin(get_site_url() + "/", path.lstrip("/"))


def make_job_slug(title: str, job_id: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return f"{slug}-{job_id}"


def parse_job_slug(slug: str):
    parts = slug.rsplit("-", 1)
    if len(parts) != 2:
        return None, None
    title_slug, id_part = parts
    try:
        return title_slug, int(id_part)
    except ValueError:
        return None, None


def job_canonical_url(job_id: int, title: str | None = None) -> str:
    """Canonical job URL — matches Next.js numeric id routes."""
    return canonical_url(f"/jobs/{job_id}")


def _jsonld_dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _employment_type(job: dict) -> str:
    wt = (job.get("work_type") or job.get("job_type") or "full_time").upper()
    mapping = {
        "FULL_TIME": "FULL_TIME",
        "PART_TIME": "PART_TIME",
        "CONTRACT": "CONTRACTOR",
        "INTERNSHIP": "INTERN",
    }
    return mapping.get(wt, wt if wt in mapping.values() else "FULL_TIME")


def _salary_block(job: dict) -> dict | None:
    smin, smax = job.get("salary_min"), job.get("salary_max")
    if not smin and not smax:
        return None
    currency = job.get("salary_currency") or "AUD"
    value: dict = {"@type": "QuantitativeValue", "unitText": "YEAR"}
    if smin:
        value["minValue"] = smin
    if smax:
        value["maxValue"] = smax
    if smin and smax and smin == smax:
        value = {"@type": "QuantitativeValue", "value": smin, "unitText": "YEAR"}
    return {
        "@type": "MonetaryAmount",
        "currency": currency,
        "value": value,
    }


def _location_block(job: dict) -> dict | list:
    arrangement = (job.get("work_arrangement") or "").lower().replace("onsite", "on_site")
    parsed = parse_job_location(job.get("location"))

    if arrangement == "remote":
        country = parsed.get("addressCountry") or "AU"
        country_name = "Australia" if country == "AU" else country
        return {
            "jobLocationType": "TELECOMMUTE",
            "applicantLocationRequirements": {
                "@type": "Country",
                "name": country_name,
            },
        }

    addr = {"@type": "PostalAddress", "addressCountry": parsed.get("addressCountry") or "AU"}
    if parsed.get("addressLocality"):
        addr["addressLocality"] = parsed["addressLocality"]
    if parsed.get("addressRegion"):
        addr["addressRegion"] = parsed["addressRegion"]
    if parsed.get("streetAddress"):
        addr["streetAddress"] = parsed["streetAddress"]
    elif job.get("location") and not parsed.get("addressLocality"):
        addr["addressLocality"] = job.get("location")

    return {"@type": "Place", "address": addr}


def job_listing_jsonld(job: dict, canonical: str) -> str:
    """Return a <script type="application/ld+json"> string for a single JobPosting."""
    org: dict = {"@type": "Organization", "name": job.get("company", "")}
    logo = job.get("company_logo")
    if logo:
        if logo.startswith("/"):
            logo = canonical_url(logo)
        org["logo"] = logo

    date_posted = infer_date_posted(job)
    valid_through = None
    if job.get("expires_at") and len(str(job["expires_at"])) >= 10:
        valid_through = str(job["expires_at"])[:10]

    schema = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": job.get("title", ""),
        "identifier": {
            "@type": "PropertyValue",
            "name": "OpenJobs",
            "value": str(job.get("id", "")),
        },
        "datePosted": date_posted or None,
        "validThrough": valid_through,
        "employmentType": _employment_type(job),
        "hiringOrganization": org,
        "description": (job.get("description") or "")[:5000],
        "url": canonical,
        "baseSalary": _salary_block(job),
    }

    loc = _location_block(job)
    if isinstance(loc, dict) and loc.get("jobLocationType"):
        schema["jobLocationType"] = loc["jobLocationType"]
        schema["applicantLocationRequirements"] = loc["applicantLocationRequirements"]
    else:
        schema["jobLocation"] = loc

    schema = {k: v for k, v in schema.items() if v is not None}
    return f'<script type="application/ld+json">{_jsonld_dumps(schema)}</script>'


def job_listing_jsonld_object(job: dict, canonical: str) -> dict:
    """Plain dict for APIs / tests (same fields as job_listing_jsonld)."""
    raw = job_listing_jsonld(job, canonical)
    start = raw.index("{")
    end = raw.rindex("}") + 1
    return json.loads(raw[start:end])


def breadcrumbs_jsonld(items: list[dict]) -> str:
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": item["name"],
                "item": canonical_url(item["url"]),
            }
            for i, item in enumerate(items)
        ],
    }
    return f'<script type="application/ld+json">{_jsonld_dumps(schema)}</script>'


NOINDEX_ROUTES = {
    "/user",
    "/employer",
    "/admin",
    "/login",
    "/register",
    "/forgot-password",
    "/reset-password.html",
    "/api/",
}


def should_noindex(path: str) -> bool:
    path = path.rstrip("/")
    for noindex_path in NOINDEX_ROUTES:
        if path == noindex_path.rstrip("/") or path.startswith(noindex_path.rstrip("/")):
            return True
    return False