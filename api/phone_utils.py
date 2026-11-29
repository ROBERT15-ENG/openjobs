"""Phone validation — Australia and Kenya (+254)."""
from __future__ import annotations

import re

_KE = re.compile(r"^\+254[17]\d{8}$")
_AU = re.compile(r"^\+614\d{8}$")


def normalize_phone(raw: str | None) -> str:
    if not raw:
        return ""
    s = re.sub(r"[\s\-()]", "", str(raw).strip())
    if s.startswith("00"):
        s = "+" + s[2:]
    if s.startswith("254") and not s.startswith("+"):
        s = "+" + s
    if s.startswith("61") and not s.startswith("+"):
        s = "+" + s
    if s.startswith("0") and len(s) == 10 and s[1] == "4":
        s = "+61" + s[1:]
    if s.startswith("0") and len(s) == 10 and s[1] in ("7", "1"):
        s = "+254" + s[1:]
    return s


def validate_phone(raw: str | None, *, country: str | None = None) -> tuple[bool, str]:
    s = normalize_phone(raw)
    if not s:
        return True, ""
    country = (country or "").upper()
    if country in ("KE", "KENYA", "KEN"):
        if _KE.match(s):
            return True, s
        return False, "Use Kenya format +2547XXXXXXXX or +2541XXXXXXXX"
    if country in ("AU", "AUSTRALIA", "AUS"):
        if _AU.match(s):
            return True, s
        return False, "Use Australia format +614XXXXXXXX"
    if _KE.match(s) or _AU.match(s):
        return True, s
    return False, "Phone must be +254 (Kenya) or +61 (Australia) mobile format"