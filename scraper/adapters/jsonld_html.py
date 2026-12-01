"""Generic careers pages — discover JobPosting JSON-LD and listing links."""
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

_JOB_LINK = re.compile(r"/job|/vacancy|/position|/careers/", re.I)


class JsonLdHtmlAdapter:
    def __init__(self, client: PoliteHttpClient, robots: RobotsCache):
        self.client = client
        self.robots = robots

    def fetch_jobs(self, employer: dict[str, Any], limit: int) -> list[RawJob]:
        start = employer["careers_url"]
        if not self.robots.can_fetch(start, start, USER_AGENT):
            return []

        resp = self.client.get(start)
        if resp.status_code != 200:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        jobs: list[RawJob] = []

        for block in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                payload = json.loads(block.string or "")
            except (json.JSONDecodeError, TypeError):
                continue
            for posting in self._iter_job_postings(payload):
                job = self._from_posting(posting, employer)
                if job:
                    jobs.append(job)
                if len(jobs) >= limit:
                    return jobs

        links: list[str] = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not _JOB_LINK.search(href):
                continue
            url = urljoin(start, href)
            if urlparse(url).netloc != urlparse(start).netloc:
                continue
            if url not in links:
                links.append(url)

        for url in links:
            if len(jobs) >= limit:
                break
            if not self.robots.can_fetch(start, url, USER_AGENT):
                continue
            detail = self.client.get(url)
            if detail.status_code != 200:
                continue
            dsoup = BeautifulSoup(detail.text, "html.parser")
            for block in dsoup.find_all("script", attrs={"type": "application/ld+json"}):
                try:
                    payload = json.loads(block.string or "")
                except (json.JSONDecodeError, TypeError):
                    continue
                for posting in self._iter_job_postings(payload):
                    job = self._from_posting(posting, employer, fallback_url=url)
                    if job:
                        jobs.append(job)
                        break
            if len(jobs) >= limit:
                break

        return jobs[:limit]

    def _iter_job_postings(self, node: Any):
        if isinstance(node, list):
            for item in node:
                yield from self._iter_job_postings(item)
        elif isinstance(node, dict):
            if node.get("@type") == "JobPosting":
                yield node
            graph = node.get("@graph")
            if graph:
                yield from self._iter_job_postings(graph)

    def _from_posting(
        self, posting: dict[str, Any], employer: dict[str, Any], fallback_url: str | None = None
    ) -> RawJob | None:
        title = (posting.get("title") or "").strip()
        if not title:
            return None
        apply_url = posting.get("url") or posting.get("hiringOrganization", {}).get("sameAs")
        if not apply_url:
            apply_url = fallback_url
        if not apply_url:
            return None
        desc = posting.get("description") or ""
        if desc and "<" in desc:
            desc = BeautifulSoup(desc, "html.parser").get_text("\n", strip=True)
        loc = self._location_from_posting(posting)
        valid = posting.get("validThrough")
        return RawJob(
            title=title,
            company=employer.get("company") or employer.get("name", ""),
            location=loc,
            description=desc,
            apply_url=apply_url,
            valid_through=valid,
        )

    def _location_from_posting(self, posting: dict[str, Any]) -> str | None:
        jl = posting.get("jobLocation")
        if isinstance(jl, list):
            jl = jl[0] if jl else None
        if not isinstance(jl, dict):
            return posting.get("jobLocationType")
        addr = jl.get("address")
        if isinstance(addr, dict):
            parts = [
                addr.get("addressLocality"),
                addr.get("addressRegion"),
                addr.get("addressCountry"),
            ]
            parts = [p for p in parts if p]
            if parts:
                return ", ".join(parts)
        return jl.get("name")