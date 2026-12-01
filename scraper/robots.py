"""robots.txt checks before fetching employer career pages."""
from __future__ import annotations

from urllib import robotparser
from urllib.parse import urljoin, urlparse

from scraper.http_client import PoliteHttpClient


def _robots_url(careers_url: str) -> str:
    parsed = urlparse(careers_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    return urljoin(base, "/robots.txt")


class RobotsCache:
    def __init__(self, client: PoliteHttpClient):
        self.client = client
        self._parsers: dict[str, robotparser.RobotFileParser] = {}

    def load(self, careers_url: str) -> robotparser.RobotFileParser:
        parsed = urlparse(careers_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin in self._parsers:
            return self._parsers[origin]

        rp = robotparser.RobotFileParser()
        rp.set_url(_robots_url(careers_url))
        try:
            resp = self.client.get(rp.url)
            if resp.status_code == 200 and resp.text:
                rp.parse(resp.text.splitlines())
            else:
                rp.parse([])
        except Exception:
            rp.parse([])

        self._parsers[origin] = rp
        return rp

    def can_fetch(self, careers_url: str, target_url: str, user_agent: str) -> bool:
        rp = self.load(careers_url)
        return rp.can_fetch(user_agent, target_url)