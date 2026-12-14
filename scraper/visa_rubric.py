"""Visa sponsorship likelihood rubric (no LLM)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

# Public wording for listings (no numeric scores shown to job seekers).
ONSHORE_ONLY_LABEL = "Onshore applicants only"

_SPONSORSHIP_LABEL_BY_SCORE: dict[int, str] = {
    90: "Employer says it sponsors visas",
    75: "Sponsorship offered to eligible candidates",
    60: "Employer says sponsorship may be available",
    40: "Sponsorship only in limited cases",
    20: "No sponsorship mentioned",
    0: "Employer says no sponsorship",
}

_SCORE_LINE_RE = re.compile(
    r"^Sponsorship likelihood:\s*(\d+)(?:/100|%)?\s*$",
    re.MULTILINE,
)
_SCORE_SUMMARY_RE = re.compile(
    r"Our sponsorship likelihood score for this listing is (\d+)/100 "
    r"based only on that wording\.",
    re.IGNORECASE,
)
def sponsorship_likelihood_label(score: int, *, onshore_only: bool = False) -> str:
    """Map rubric integer to plain-words label (int kept for sorting/filtering only)."""
    if onshore_only:
        return ONSHORE_ONLY_LABEL
    return _SPONSORSHIP_LABEL_BY_SCORE.get(int(score), "No sponsorship mentioned")


def format_sponsorship_line(score: int, *, onshore_only: bool = False) -> str:
    return f"Sponsorship: {sponsorship_likelihood_label(score, onshore_only=onshore_only)}"


def rewrite_sponsorship_likelihood_text(
    text: str,
    *,
    onshore_only: bool = False,
) -> str:
    """Replace numeric likelihood lines/sentences in stored or legacy description text."""

    def _line_sub(m: re.Match[str]) -> str:
        return format_sponsorship_line(int(m.group(1)), onshore_only=onshore_only)

    def _summary_sub(m: re.Match[str]) -> str:
        label = sponsorship_likelihood_label(int(m.group(1)), onshore_only=onshore_only)
        return (
            f'OpenJobs assigns this listing the sponsorship label "{label}" '
            "based only on that wording."
        )

    out = _SCORE_LINE_RE.sub(_line_sub, text)
    out = _SCORE_SUMMARY_RE.sub(_summary_sub, out)
    return out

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