"""Knockout question templates by employer country."""
from __future__ import annotations

TEMPLATES = {
    "AU": [
        {
            "prompt": "Do you have the right to work in Australia without sponsorship?",
            "kind": "yes_no",
            "choices": ["yes", "no"],
        },
        {
            "prompt": "Will you require employer visa sponsorship?",
            "kind": "yes_no",
            "choices": ["yes", "no"],
        },
    ],
    "KE": [
        {
            "prompt": "Are you a Kenyan citizen or hold a valid Kenya work permit?",
            "kind": "yes_no",
            "choices": ["yes", "no"],
        },
        {
            "prompt": "Highest qualification level",
            "kind": "choice",
            "choices": ["KCSE", "Certificate", "Diploma", "Degree", "Masters", "Doctorate"],
        },
        {
            "prompt": "Professional body registration (if applicable)",
            "kind": "choice",
            "choices": [
                "None / not applicable",
                "NCK (Nursing)",
                "ICPAK (Accountants)",
                "EBK (Engineers)",
                "Other registered body",
            ],
        },
        {
            "prompt": "County or city you are willing to work in",
            "kind": "choice",
            "choices": [
                "Nairobi",
                "Mombasa",
                "Kisumu",
                "Nakuru",
                "Eldoret",
                "Remote within Kenya",
                "Other",
            ],
        },
    ],
}


def templates_for_country(country: str | None) -> list[dict]:
    code = (country or "AU").strip().upper()
    if code in ("KENYA",):
        code = "KE"
    if code in ("AUSTRALIA", "AUS"):
        code = "AU"
    return [dict(t) for t in TEMPLATES.get(code, TEMPLATES["AU"])]