"""robots.txt checks before fetching employer career pages (fail closed)."""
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
        self._host_status: dict[str, str] = {}

    def host_status(self, careers_url: str) -> str:
        origin = self._origin(careers_url)
        return self._host_status.get(origin, "unknown")

    def _origin(self, careers_url: str) -> str:
        parsed = urlparse(careers_url)
        return f"{parsed.scheme}://{parsed.netloc}".lower()

    def load(self, careers_url: str) -> robotparser.RobotFileParser | None:
        origin = self._origin(careers_url)
        if origin in self._parsers:
            return self._parsers[origin]

        rp = robotparser.RobotFileParser()
        rp.set_url(_robots_url(careers_url))
        try:
            resp = self.client.get(rp.url)
            if resp.status_code == 200 and resp.text and resp.text.strip():
                rp.parse(resp.text.splitlines())
                self._host_status[origin] = "open"
            else:
                self._host_status[origin] = "closed"
                self._parsers[origin] = rp
                return None
        except Exception:
            self._host_status[origin] = "closed"
            self._parsers[origin] = rp
            return None

        self._parsers[origin] = rp
        return rp

    def can_fetch(self, careers_url: str, target_url: str, user_agent: str) -> bool:
        origin = self._origin(careers_url)
        if self._host_status.get(origin) == "closed":
            return False
        rp = self.load(careers_url)
        if rp is None or self._host_status.get(origin) == "closed":
            return False
        return rp.can_fetch(user_agent, target_url)