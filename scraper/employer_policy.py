"""Employer ToS / automation permission gate."""
from __future__ import annotations

from typing import Any


def scrape_allowed(employer: dict[str, Any]) -> tuple[bool, str]:
    permission = (employer.get("permission") or "").strip().lower()
    if permission == "written":
        return True, ""

    tos = employer.get("tos_allows_automation", True)
    if isinstance(tos, str):
        tos = tos.strip().lower()
    if tos in (True, "true", "yes"):
        return True, ""
    if tos in (False, "false", "no", "blocked", "high_risk", "high-risk"):
        return False, f"tos_allows_automation={tos!r}"
    return True, ""