"""Strip street addresses, buildings, PO boxes, and postcodes from location strings."""
from __future__ import annotations

import re

_STREET_SEGMENT = re.compile(
    r"^\d+\s|[#]\s*\d|"
    r"\b(street|st\.?|road|rd\.?|avenue|ave\.?|boulevard|blvd\.?|drive|dr\.?|"
    r"lane|ln\.?|crescent|cres\.?|court|ct\.?|way|highway|hwy\.?|parade|pde\.?)\b",
    re.IGNORECASE,
)

_AU_POSTCODE = re.compile(r"\b\d{4}\b")
_PO_BOX = re.compile(r"\bP\.?\s*O\.?\s*Box\s+\d+", re.I)
_BUILDING = re.compile(
    r"\b(level|suite|floor|building|tower)\s+[\w\d\-]+",
    re.I,
)


def _looks_like_street(segment: str) -> bool:
    return bool(_STREET_SEGMENT.search(segment.strip()))


def _public_tail(raw: str) -> str:
    lower = raw.lower()
    if lower in ("remote", "work from home", "wfh") or "remote" in lower and "," not in raw:
        return raw
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    while parts and _looks_like_street(parts[0]):
        parts.pop(0)
    if not parts:
        return raw
    return ", ".join(parts)


def clean_location(raw: str | None) -> str | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return text
    text = _PO_BOX.sub("", text)
    text = _BUILDING.sub("", text)
    text = _AU_POSTCODE.sub("", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r",\s*,", ",", text).strip(" ,")
    return _public_tail(text)