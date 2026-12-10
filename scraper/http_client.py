"""Polite HTTP client with per-host rate limiting."""
from __future__ import annotations

import time
from typing import Optional
from urllib.parse import urlparse

import requests

from scraper.constants import USER_AGENT

_DEFAULT_MIN_INTERVAL = 2.0
_last_request: dict[str, float] = {}


class PoliteHttpClient:
    def __init__(
        self,
        min_interval: float = _DEFAULT_MIN_INTERVAL,
        timeout: float = 30.0,
        session: Optional[requests.Session] = None,
    ):
        self.min_interval = min_interval
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/json,*/*;q=0.8",
                "Accept-Language": "en-AU,en;q=0.9",
            }
        )

    def _throttle(self, url: str) -> None:
        host = urlparse(url).netloc.lower()
        now = time.monotonic()
        last = _last_request.get(host, 0.0)
        wait = self.min_interval - (now - last)
        if wait > 0:
            time.sleep(wait)
        _last_request[host] = time.monotonic()

    def get(self, url: str, **kwargs) -> requests.Response:
        self._throttle(url)
        kwargs.setdefault("timeout", self.timeout)
        return self.session.get(url, **kwargs)

    def post(self, url: str, **kwargs) -> requests.Response:
        self._throttle(url)
        kwargs.setdefault("timeout", self.timeout)
        return self.session.post(url, **kwargs)