"""Load employer YAML config."""
from __future__ import annotations

import os
from typing import Any

import yaml

_DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "config", "employers.yaml")


def load_employers(path: str | None = None) -> list[dict[str, Any]]:
    path = path or os.environ.get("SCRAPER_EMPLOYERS_CONFIG", _DEFAULT_PATH)
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    employers = list(data.get("employers") or [])
    return [e for e in employers if e.get("enabled", True)]