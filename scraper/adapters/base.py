"""Adapter registry for employer ATS / careers sites."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from scraper.http_client import PoliteHttpClient
from scraper.robots import RobotsCache


@dataclass
class RawJob:
    title: str
    company: str
    location: str | None
    description: str
    apply_url: str
    valid_through: str | None = None
    work_type: str | None = None
    work_arrangement: str | None = None
    salary_text: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class EmployerAdapter(Protocol):
    def fetch_jobs(self, employer: dict[str, Any], limit: int) -> list[RawJob]:
        ...


def get_adapter(name: str, client: PoliteHttpClient, robots: RobotsCache) -> EmployerAdapter:
    if name == "workday":
        from scraper.adapters.workday import WorkdayAdapter

        return WorkdayAdapter(client, robots)
    if name in ("json_ld_html", "generic_html"):
        from scraper.adapters.jsonld_html import JsonLdHtmlAdapter

        return JsonLdHtmlAdapter(client, robots)
    if name == "smartrecruiters":
        from scraper.adapters.smartrecruiters import SmartRecruitersAdapter

        return SmartRecruitersAdapter(client, robots)
    raise ValueError(f"Unknown adapter: {name}")