"""Workday (myworkdayjobs.com) JSON job search adapter."""
from __future__ import annotations

import json
from html import unescape
from typing import Any
from urllib.parse import urljoin, urlparse

from scraper.adapters.base import RawJob
from scraper.constants import USER_AGENT
from scraper.http_client import PoliteHttpClient
from scraper.robots import RobotsCache


class WorkdayAdapter:
    def __init__(self, client: PoliteHttpClient, robots: RobotsCache):
        self.client = client
        self.robots = robots

    def _api_url(self, employer: dict[str, Any]) -> str:
        base = employer["careers_url"].rstrip("/")
        tenant = employer["workday_tenant"]
        site = employer["workday_site"]
        return f"{base}/wday/cxs/{tenant}/{site}/jobs"

    def _detail_url(self, employer: dict[str, Any], external_path: str) -> str:
        base = employer["careers_url"].rstrip("/")
        return urljoin(base + "/", external_path.lstrip("/"))

    def fetch_jobs(self, employer: dict[str, Any], limit: int) -> list[RawJob]:
        api = self._api_url(employer)
        careers = employer["careers_url"]
        if not self.robots.can_fetch(careers, api, USER_AGENT):
            return []

        jobs: list[RawJob] = []
        offset = 0
        page_size = min(20, limit)

        while len(jobs) < limit:
            body = {"appliedFacets": {}, "limit": page_size, "offset": offset, "searchText": ""}
            resp = self.client.post(api, json=body, headers={"Content-Type": "application/json"})
            if resp.status_code != 200:
                break
            data = resp.json()
            postings = data.get("jobPostings") or []
            if not postings:
                break

            for item in postings:
                if len(jobs) >= limit:
                    break
                title = unescape(item.get("title") or "").strip()
                ext_path = item.get("externalPath") or item.get("bulletFields", [""])[0]
                if not title or not ext_path:
                    continue
                apply_url = self._detail_url(employer, ext_path)
                if not self.robots.can_fetch(careers, apply_url, USER_AGENT):
                    continue

                locations = item.get("locationsText") or item.get("location") or ""
                work_type = item.get("timeType") or item.get("employmentType")
                description, valid_through, extra = self._fetch_detail(employer, ext_path)
                jobs.append(
                    RawJob(
                        title=title,
                        company=employer.get("company") or employer.get("name", ""),
                        location=str(locations).strip() or None,
                        description=description,
                        apply_url=apply_url,
                        valid_through=valid_through,
                        work_type=extra.get("work_type") or work_type,
                        work_arrangement=extra.get("work_arrangement"),
                        salary_text=extra.get("salary"),
                    )
                )

            offset += page_size
            if offset >= int(data.get("total", 0)):
                break

        return jobs

    def _fetch_detail(
        self, employer: dict[str, Any], external_path: str
    ) -> tuple[str, str | None, dict[str, str | None]]:
        base = employer["careers_url"].rstrip("/")
        tenant = employer["workday_tenant"]
        site = employer["workday_site"]
        slug = external_path.strip("/")
        if not slug.startswith("job/"):
            slug = f"job/{slug}"
        api = f"{base}/wday/cxs/{tenant}/{site}/{slug}"
        careers = employer["careers_url"]
        if not self.robots.can_fetch(careers, api, USER_AGENT):
            return "", None, {}
        try:
            resp = self.client.get(api)
            if resp.status_code != 200:
                return "", None, {}
            info = resp.json().get("jobPostingInfo") or {}
            desc = info.get("jobDescription") or ""
            if desc:
                from bs4 import BeautifulSoup

                desc = BeautifulSoup(desc, "html.parser").get_text("\n", strip=True)
            extra = {
                "work_type": info.get("timeType") or info.get("workerSubType"),
                "work_arrangement": None,
                "salary": None,
            }
            end = info.get("endDate") or info.get("jobRequisitionEndDate")
            return desc, end, extra
        except (json.JSONDecodeError, KeyError):
            return "", None, {}