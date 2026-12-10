"""SmartRecruiters public employer job pages only (no api.smartrecruiters.com)."""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from scraper.adapters.base import RawJob
from scraper.constants import USER_AGENT
from scraper.http_client import PoliteHttpClient
from scraper.robots import RobotsCache

_JOBS_ORIGIN = "https://jobs.smartrecruiters.com"
_ROBOTS_URL = f"{_JOBS_ORIGIN}/robots.txt"
_API_HOST = "api.smartrecruiters.com"
_JOB_PATH = re.compile(
    r"(?:https?://jobs\.smartrecruiters\.com)?/([A-Za-z0-9_-]+)/([0-9]+)",
    re.I,
)


class SmartRecruitersAdapter:
    """Scrape https://jobs.smartrecruiters.com/<company> listing + job pages."""

    def __init__(self, client: PoliteHttpClient, robots: RobotsCache):
        self.client = client
        self.robots = robots
        self._robots_checked = False

    def _ensure_jobs_robots(self) -> bool:
        if self._robots_checked:
            return self.robots.host_status(_JOBS_ORIGIN) != "closed"
        self._robots_checked = True
        self.robots.load(_ROBOTS_URL)
        return self.robots.host_status(_JOBS_ORIGIN) != "closed"

    def _blocked_url(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        if _API_HOST in host:
            return True
        if not self.robots.can_fetch(_JOBS_ORIGIN, url, USER_AGENT):
            return True
        return False

    def fetch_jobs(self, employer: dict[str, Any], limit: int) -> list[RawJob]:
        if not self._ensure_jobs_robots():
            return []

        company_id = employer["smartrecruiters_company_id"]
        listing_url = employer.get("careers_url") or f"{_JOBS_ORIGIN}/{company_id}"
        parsed = urlparse(listing_url)
        if _API_HOST in parsed.netloc.lower():
            listing_url = f"{_JOBS_ORIGIN}/{company_id}"

        if self._blocked_url(listing_url):
            return []

        resp = self.client.get(listing_url)
        if resp.status_code != 200:
            return []

        job_urls = self._discover_job_urls(resp.text, company_id, listing_url)
        jobs: list[RawJob] = []
        for job_url in job_urls:
            if len(jobs) >= limit:
                break
            if self._blocked_url(job_url):
                continue
            raw = self._fetch_job_page(job_url, employer)
            if raw:
                jobs.append(raw)
        return jobs[:limit]

    def _discover_job_urls(self, html: str, company_id: str, base_url: str) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for match in _JOB_PATH.finditer(html):
            slug, posting_id = match.group(1), match.group(2)
            if slug.lower() != company_id.lower():
                continue
            url = f"{_JOBS_ORIGIN}/{slug}/{posting_id}"
            key = url.lower()
            if key in seen:
                continue
            seen.add(key)
            ordered.append(url)

        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            full = urljoin(base_url, href)
            m = _JOB_PATH.search(full)
            if not m or m.group(1).lower() != company_id.lower():
                continue
            url = f"{_JOBS_ORIGIN}/{m.group(1)}/{m.group(2)}"
            key = url.lower()
            if key in seen:
                continue
            seen.add(key)
            ordered.append(url)
        return ordered

    def _fetch_job_page(self, job_url: str, employer: dict[str, Any]) -> RawJob | None:
        resp = self.client.get(job_url)
        if resp.status_code != 200:
            return None
        posting = self._json_ld_job_posting(resp.text)
        if not posting:
            return None
        title = (posting.get("title") or posting.get("name") or "").strip()
        if not title:
            return None
        description = self._description_from_posting(posting)
        location = self._location_from_posting(posting)
        apply_url = posting.get("url") or job_url
        valid_through = posting.get("validThrough")
        work_type = None
        emp_type = posting.get("employmentType")
        if isinstance(emp_type, list):
            work_type = ", ".join(str(x) for x in emp_type if x)
        elif emp_type:
            work_type = str(emp_type)
        return RawJob(
            title=title,
            company=employer.get("company") or employer.get("name", ""),
            location=location,
            description=description,
            apply_url=apply_url,
            valid_through=valid_through,
            work_type=work_type,
            work_arrangement=None,
            salary_text=None,
        )

    def _json_ld_job_posting(self, html: str) -> dict[str, Any] | None:
        soup = BeautifulSoup(html, "html.parser")
        for block in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                payload = json.loads(block.string or "")
            except (json.JSONDecodeError, TypeError):
                continue
            for posting in self._iter_job_postings(payload):
                return posting
        return None

    def _iter_job_postings(self, node: Any):
        if isinstance(node, list):
            for item in node:
                yield from self._iter_job_postings(item)
        elif isinstance(node, dict):
            t = node.get("@type")
            if t == "JobPosting" or (isinstance(t, list) and "JobPosting" in t):
                yield node
            for key in ("@graph", "itemListElement", "mainEntity"):
                if key in node:
                    yield from self._iter_job_postings(node[key])

    def _description_from_posting(self, posting: dict[str, Any]) -> str:
        desc = posting.get("description") or ""
        if isinstance(desc, str):
            return BeautifulSoup(desc, "html.parser").get_text("\n", strip=True)
        return str(desc)

    def _location_from_posting(self, posting: dict[str, Any]) -> str | None:
        loc = posting.get("jobLocation")
        if isinstance(loc, list):
            loc = loc[0] if loc else None
        if isinstance(loc, dict):
            addr = loc.get("address") or loc
            if isinstance(addr, dict):
                parts = [addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")]
                text = ", ".join(p for p in parts if p)
                return text or None
        if isinstance(loc, str):
            return loc
        return None