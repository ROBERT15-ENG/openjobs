"""Map job text to shared PRESET_JOB_CATEGORIES (never General if another fits)."""
from __future__ import annotations

import re

from scraper.constants import PRESET_JOB_CATEGORIES

_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Aged Care", re.compile(r"aged\s+care|residential\s+care|home\s+care", re.I)),
    ("Healthcare/Nursing", re.compile(r"nurse|nursing|midwife|clinical|hospital|health\s+care", re.I)),
    ("Education/Academic", re.compile(r"lecturer|professor|academic|university|research\s+fellow|tutor", re.I)),
    ("Mining", re.compile(r"underground|open\s+pit|geologist|mine\s+site|fifo", re.I)),
    ("Trades", re.compile(r"electrician|plumber|carpenter|boilermaker|fitter|welder", re.I)),
    ("Hospitality", re.compile(r"chef|barista|hospitality|hotel|restaurant", re.I)),
    ("Software Development", re.compile(r"software\s+developer|full\s+stack|backend|frontend|programmer", re.I)),
    ("Engineering", re.compile(r"engineer|civil|mechanical|electrical\s+engineer", re.I)),
    ("Data Science", re.compile(r"data\s+scientist|machine\s+learning|ml\s+engineer", re.I)),
    ("Admin/Office", re.compile(r"administration|administrative|office\s+manager|receptionist", re.I)),
    ("Transport/Logistics", re.compile(r"driver|logistics|warehouse|forklift", re.I)),
    ("Construction", re.compile(r"construction|site\s+supervisor|formwork", re.I)),
    ("Manufacturing/Meat processing", re.compile(r"abattoir|meat\s+processing|boning|slaughter", re.I)),
    ("Science/Research", re.compile(r"research\s+officer|laboratory|scientist", re.I)),
    ("Retail", re.compile(r"retail|store\s+manager|sales\s+assistant", re.I)),
]


def infer_category(title: str, description: str, fallback: str) -> str:
    text = f"{title}\n{description}"
    for cat, pat in _RULES:
        if pat.search(text) and cat in PRESET_JOB_CATEGORIES:
            return cat
    if fallback and fallback in PRESET_JOB_CATEGORIES and fallback != "General":
        return fallback
    for cat, pat in _RULES:
        if pat.search(fallback) and cat in PRESET_JOB_CATEGORIES:
            return cat
    if fallback in PRESET_JOB_CATEGORIES:
        return fallback
    return "General"