"""SmartRecruiters public postings API (employer careers sites only)."""
from __future__ import annotations

from typing import Any
from scraper.adapters.base import RawJob
from scraper.constants import USER_AGENT
from scraper.http_client import PoliteHttpClient
from scraper.robots import RobotsCache

_API_BASE = "https://api.smartrecruiters.com/v1"


class SmartRecruitersAdapter:
    def __init__(self, client: PoliteHttpClient, robots: RobotsCache):
        self.client = client
        self.robots = robots

    def fetch_jobs(self, employer: dict[str, Any], limit: int) -> list[RawJob]:
        careers = employer["careers_url"]
        company_id = employer["smartrecruiters_company_id"]
        list_url = f"{_API_BASE}/companies/{company_id}/postings"
        if not self.robots.can_fetch(careers, careers, USER_AGENT):
            return []

        jobs: list[RawJob] = []
        offset = 0
        page = min(100, limit)

        while len(jobs) < limit:
            url = f"{list_url}?limit={page}&offset={offset}"
            if not self.robots.can_fetch(careers, url, USER_AGENT):
                break
            resp = self.client.get(url, headers={"Accept": "application/json"})
            if resp.status_code != 200:
                break
            data = resp.json()
            content = data.get("content") or []
            if not content:
                break

            for item in content:
                if len(jobs) >= limit:
                    break
                posting_id = item.get("id")
                if not posting_id:
                    continue
                detail_url = f"{_API_BASE}/companies/{company_id}/postings/{posting_id}"
                if not self.robots.can_fetch(careers, detail_url, USER_AGENT):
                    continue
                detail = self.client.get(detail_url, headers={"Accept": "application/json"})
                if detail.status_code != 200:
                    continue
                posting = detail.json()
                job_ad = posting.get("jobAd") or {}
                sections = job_ad.get("sections") or {}
                text_parts = []
                for key in ("jobDescription", "qualifications", "additionalInformation"):
                    sec = sections.get(key) or {}
                    text_parts.append(sec.get("text") or "")
                description = "\n".join(p for p in text_parts if p).strip()
                apply_url = posting.get("postingUrl") or posting.get("ref")
                if not apply_url:
                    apply_url = f"https://jobs.smartrecruiters.com/{company_id}/{posting_id}"
                loc = posting.get("location") or {}
                loc_parts = [loc.get("city"), loc.get("region"), loc.get("country")]
                location = ", ".join(p for p in loc_parts if p) or None
                wt = posting.get("typeOfEmployment") or {}
                work_type = wt.get("label")
                jobs.append(
                    RawJob(
                        title=(posting.get("name") or "").strip(),
                        company=employer.get("company") or employer.get("name", ""),
                        location=location,
                        description=description,
                        apply_url=apply_url,
                        valid_through=posting.get("expirationDate") or posting.get("postingExpiryDate"),
                        work_type=work_type,
                        work_arrangement=None,
                        salary_text=None,
                    )
                )

            offset += page
            if offset >= int(data.get("totalFound", 0)):
                break

        return jobs[:limit]