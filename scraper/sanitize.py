"""Remove emails, phone numbers, and obvious contact/recruiter names from published text."""
from __future__ import annotations

import re

_EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE = re.compile(
    r"(?:\+?\d{1,3}[\s\-]?)?"
    r"(?:\(?\d{2,4}\)?[\s\-]?)?"
    r"\d{3,4}[\s\-]?\d{3,4}(?:[\s\-]?\d{3,4})?"
)
_CONTACT_LINE = re.compile(
    r"^(?:contact|for (?:questions|enquiries)|email|phone|tel|recruiter)\s*[:\-].*$",
    re.I | re.M,
)
_NAME_AFTER_CONTACT = re.compile(
    r"\b(?:contact|recruiter|hiring manager)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})",
    re.I,
)


def sanitize_text(text: str | None) -> str:
    if not text:
        return ""
    out = text
    out = _EMAIL.sub("[redacted]", out)
    out = _PHONE.sub("[redacted]", out)
    out = _CONTACT_LINE.sub("", out)
    out = _NAME_AFTER_CONTACT.sub(r"\1 [redacted]", out)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def truncate_to_one_sentence(text: str, max_chars: int = 220) -> str:
    text = sanitize_text(text).strip()
    if not text:
        return ""
    for sep in (". ", "; ", " — ", " - "):
        if sep in text:
            first = text.split(sep, 1)[0].strip()
            if len(first) >= 20:
                text = first + ("." if not first.endswith(".") else "")
                break
    if len(text) > max_chars:
        text = text[: max_chars - 3].rstrip() + "..."
    return text