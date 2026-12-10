"""Takedown denylist — employer ids and apply URLs."""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

import yaml

_DEFAULT = os.path.join(os.path.dirname(__file__), "config", "denylist.yaml")


def load_denylist(path: str | None = None) -> dict[str, set[str]]:
    path = path or os.environ.get("SCRAPER_DENYLIST", _DEFAULT)
    employers: set[str] = set()
    urls: set[str] = set()
    if not os.path.isfile(path):
        return {"employers": employers, "urls": urls}
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    for e in data.get("employers") or []:
        employers.add(str(e).strip().lower())
    for u in data.get("urls") or []:
        urls.add(_norm_url(str(u)))
    return {"employers": employers, "urls": urls}


def _norm_url(url: str) -> str:
    return url.strip().lower().rstrip("/")


def is_denied(job: dict[str, Any], denylist: dict[str, set[str]]) -> bool:
    eid = (job.get("employer_id") or "").strip().lower()
    if eid and eid in denylist.get("employers", set()):
        return True
    url = job.get("apply_url") or job.get("source_url")
    if url and _norm_url(url) in denylist.get("urls", set()):
        return True
    return False


def filter_denied(jobs: list[dict], denylist: dict[str, set[str]]) -> list[dict]:
    return [j for j in jobs if not is_denied(j, denylist)]