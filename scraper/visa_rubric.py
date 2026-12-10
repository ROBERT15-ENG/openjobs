"""Visa sponsorship likelihood rubric (no LLM)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_EXCLUDE = [
    re.compile(p, re.I)
    for p in [
        r"no\s+visa\s+sponsorship",
        r"visa\s+sponsorship\s+is\s+not\s+available",
        r"sponsorship\s+is\s+not\s+available",
        r"unable\s+to\s+sponsor",
        r"will\s+not\s+sponsor",
        r"must\s+have\s+(?:full\s+)?(?:unrestricted\s+)?work\s+rights",
        r"must\s+have\s+current\s+valid\s+work\s+rights",
        r"existing\s+work\s+rights\s+required",
        r"australian\s+citizen(?:ship)?\s+or\s+permanent\s+resident\s+only",
        r"pr\s+or\s+citizen\s+only",
        r"right\s+to\s+work\s+in\s+australia\s+(?:is\s+)?required",
    ]
]

_SCORED = [
    (90, [
        r"will\s+sponsor",
        r"commitment\s+to\s+sponsor",
        r"guaranteed\s+visa\s+sponsorship",
        r"we\s+sponsor\s+visas",
    ]),
    (75, [
        r"visa\s+sponsorship\s+(?:is\s+)?(?:available|offered|provided)",
        r"sponsorship\s+(?:is\s+)?(?:available|offered)",
        r"eligible\s+for\s+sponsorship",
        r"482\s+visa\s+sponsorship",
        r"tss\s+visa",
    ]),
    (60, [
        r"sponsorship\s+may\s+be\s+available",
        r"may\s+consider\s+sponsorship",
        r"will\s+be\s+considered\s+for\s+sponsorship",
        r"sponsorship\s+considered\s+on\s+a\s+case[\s-]by[\s-]case",
    ]),
    (40, [
        r"onshore\s+applicants\s+only",
        r"must\s+be\s+located\s+in\s+australia",
        r"sponsorship\s+if\s+applicable",
        r"where\s+applicable.*sponsor",
    ]),
    (20, [
        r"overseas\s+applicants\s+welcome",
        r"international\s+applicants\s+welcome",
        r"relocation\s+(?:package\s+)?(?:is\s+)?(?:available|offered|assistance)",
        r"global\s+talent",
    ]),
]

_ONSHORE_ONLY = re.compile(
    r"onshore\s+applicants\s+only|"
    r"australia[\s-]based\s+applicants\s+only|"
    r"must\s+(?:currently\s+)?be\s+in\s+australia",
    re.I,
)


@dataclass
class VisaAssessment:
    include: bool
    visa_sponsorship: bool
    sponsorship_likelihood: int
    onshore_only: bool
    quote: str


def _find_quote(text: str, pattern: re.Pattern[str]) -> Optional[str]:
    m = pattern.search(text)
    if not m:
        return None
    start = max(0, m.start() - 40)
    end = min(len(text), m.end() + 80)
    snippet = text[start:end].strip()
    snippet = re.sub(r"\s+", " ", snippet)
    return snippet


def assess_visa_sponsorship(title: str, description: str) -> VisaAssessment:
    text = f"{title}\n{description}"
    normalized = re.sub(r"\s+", " ", text)

    for pat in _EXCLUDE:
        if pat.search(normalized):
            q = _find_quote(normalized, pat) or pat.pattern
            return VisaAssessment(
                include=False,
                visa_sponsorship=False,
                sponsorship_likelihood=0,
                onshore_only=bool(_ONSHORE_ONLY.search(normalized)),
                quote=q,
            )

    best_score = None
    best_quote = ""
    for score, patterns in _SCORED:
        for raw in patterns:
            pat = re.compile(raw, re.I)
            if pat.search(normalized):
                q = _find_quote(normalized, pat) or raw
                if best_score is None or score > best_score:
                    best_score = score
                    best_quote = q

    if best_score is None:
        positive = re.compile(
            r"overseas\s+applicants\s+welcome|"
            r"international\s+applicants\s+welcome|"
            r"relocation\s+(?:package\s+)?(?:available|offered|assistance)|"
            r"sponsorship\s+(?:may\s+be\s+)?(?:available|considered|offered)|"
            r"visa\s+sponsorship\s+(?:may\s+be\s+)?(?:available|considered|offered)",
            re.I,
        )
        if not positive.search(normalized):
            return VisaAssessment(
                include=False,
                visa_sponsorship=False,
                sponsorship_likelihood=0,
                onshore_only=False,
                quote="",
            )
        return VisaAssessment(
            include=True,
            visa_sponsorship=True,
            sponsorship_likelihood=20,
            onshore_only=bool(_ONSHORE_ONLY.search(normalized)),
            quote="Mentions visa or international applicants (weak signal).",
        )

    onshore = bool(_ONSHORE_ONLY.search(normalized))
    if best_score == 40 and onshore:
        onshore = True

    return VisaAssessment(
        include=True,
        visa_sponsorship=best_score >= 20,
        sponsorship_likelihood=best_score,
        onshore_only=onshore,
        quote=best_quote,
    )