#!/usr/bin/env python3
"""Parse scraped AU location strings into structured address parts."""

from __future__ import annotations

import re
from typing import TypedDict


class ParsedLocation(TypedDict, total=False):
    addressLocality: str
    addressRegion: str
    streetAddress: str
    addressCountry: str
    raw: str


_AU_REGIONS = {
    "NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT",
    "New South Wales", "Victoria", "Queensland", "South Australia",
    "Western Australia", "Tasmania", "Northern Territory",
    "Australian Capital Territory",
}

_REGION_ABBREV = {
    "New South Wales": "NSW",
    "Victoria": "VIC",
    "Queensland": "QLD",
    "South Australia": "SA",
    "Western Australia": "WA",
    "Tasmania": "TAS",
    "Northern Territory": "NT",
    "Australian Capital Territory": "ACT",
}

# "AU: Melbourne: (260 Burwood Rd)" or "AU: Melbourne, VIC"
_AU_COLON = re.compile(
    r"^AU:\s*(?P<city>[^:]+?)(?:\s*:\s*\((?P<street>[^)]+)\)|\s*,\s*(?P<region>[A-Z]{2,3}))?\s*$",
    re.IGNORECASE,
)


def parse_job_location(location: str | None, *, default_country: str = "AU") -> ParsedLocation:
    raw = (location or "").strip()
    out: ParsedLocation = {"raw": raw}
    if not raw:
        out["addressCountry"] = default_country
        return out

    if raw.lower() in ("remote", "work from home", "wfh"):
        return out

    m = _AU_COLON.match(raw)
    if m:
        city = (m.group("city") or "").strip()
        if city:
            out["addressLocality"] = city.title() if city.islower() else city
        street = m.group("street")
        if street:
            out["streetAddress"] = street.strip()
        region = m.group("region")
        if region:
            out["addressRegion"] = region.upper()
        out["addressCountry"] = default_country
        return out

    paren = re.search(r"\(([^)]+)\)\s*$", raw)
    if paren:
        out["streetAddress"] = paren.group(1).strip()
        raw = raw[: paren.start()].strip()

    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) >= 2:
        last = parts[-1]
        if last.upper() in {r.upper() for r in _AU_REGIONS} or last.upper() in _AU_REGIONS:
            out["addressRegion"] = _REGION_ABBREV.get(last, last.upper()[:3] if len(last) <= 3 else last)
            out["addressLocality"] = parts[-2]
        else:
            out["addressLocality"] = parts[0]
    elif parts:
        out["addressLocality"] = parts[0]

    out["addressCountry"] = default_country
    return out