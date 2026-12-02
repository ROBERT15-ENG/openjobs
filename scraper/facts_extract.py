"""Extract structured facts from ad text for key-facts only (not for republication)."""
from __future__ import annotations

import re

_SALARY = re.compile(
    r"(\$\s?\d[\d,]*(?:\s*[-–]\s*\$?\s?\d[\d,]*)?(?:\s*(?:per\s+)?(?:annum|pa|p\.a\.|year))?)",
    re.I,
)
_WORK_TYPE = re.compile(
    r"\b(full[\s-]?time|part[\s-]?time|casual|contract|fixed[\s-]?term|permanent|variable[\s-]?time)\b",
    re.I,
)
_ARRANGEMENT = re.compile(
    r"\b(remote|hybrid|on[\s-]?site|on[\s-]?premises|work from home|wfh)\b",
    re.I,
)


def extract_work_type(text: str) -> str | None:
    m = _WORK_TYPE.search(text or "")
    if not m:
        return None
    return m.group(1).replace("-", " ").strip().lower()


def extract_work_arrangement(text: str) -> str | None:
    m = _ARRANGEMENT.search(text or "")
    if not m:
        return None
    val = m.group(1).replace("-", " ").strip().lower()
    if val in ("wfh", "work from home"):
        return "remote"
    return val


def extract_salary(text: str) -> str | None:
    m = _SALARY.search(text or "")
    return sanitize_salary(m.group(1)) if m else None


def sanitize_salary(raw: str) -> str:
    return re.sub(r"\s+", " ", raw.strip())