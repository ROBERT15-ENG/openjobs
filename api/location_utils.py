"""Public location formatting — never expose street addresses."""
import re

_STREET_LINE = re.compile(
    r"^\s*\d+[\w\s,.-]*(?:street|st\.?|road|rd\.?|avenue|ave\.?|drive|dr\.?|"
    r"lane|ln\.?|way|court|ct\.?|boulevard|blvd\.?|place|pl\.?|crescent|cres\.?)\b",
    re.IGNORECASE,
)
_UNIT_PREFIX = re.compile(r"^\s*(?:unit|suite|level|floor|shop)\s+", re.IGNORECASE)


def _looks_like_street(part: str) -> bool:
    if not part:
        return False
    if _STREET_LINE.match(part):
        return True
    if re.match(r"^\d+\s+\S", part):
        return True
    return bool(re.search(r"\b(po box|p\.?o\.?\s*box)\b", part, re.IGNORECASE))


def sanitize_public_location(location: str | None) -> str | None:
    """Reduce a location string to city, state, and country where possible."""
    if location is None:
        return None
    loc = str(location).strip()
    if not loc:
        return loc
    loc = _UNIT_PREFIX.sub("", loc)
    parts = [p.strip() for p in re.split(r"[,/|]", loc) if p.strip()]
    if not parts:
        return loc
    while parts and _looks_like_street(parts[0]):
        parts.pop(0)
    if not parts:
        return None
    if len(parts) >= 3:
        return ", ".join(parts[-3:])
    if len(parts) == 2:
        return ", ".join(parts)
    only = parts[0]
    return None if _looks_like_street(only) else only