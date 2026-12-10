"""
Live sponsorship statistics aggregated from the SQLite jobs table.
Likelihood scores use stored columns when present; otherwise a deterministic
keyword analysis of public listing text (title, description, summaries).
"""
from __future__ import annotations

import datetime
import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Default in-memory cache / HTTP max-age for public stats API (24 hours).
SPONSORSHIP_STATS_TTL_DEFAULT_SEC = 86400


def sponsorship_stats_cache_note(ttl_sec: int) -> str:
    """Human-readable cache refresh note for methodology copy."""
    if ttl_sec == 86400:
        return (
            "Aggregates recompute at most once every 24 hours "
            "(86400 seconds; in-memory cache; SPONSORSHIP_STATS_TTL to override)."
        )
    if ttl_sec >= 86400 and ttl_sec % 86400 == 0:
        days = ttl_sec // 86400
        unit = "day" if days == 1 else "days"
        return (
            f"Aggregates recompute at most once every {days} {unit} "
            f"({ttl_sec} seconds; in-memory cache; SPONSORSHIP_STATS_TTL to override)."
        )
    return (
        f"Aggregates recompute at most once every {ttl_sec} seconds "
        f"(in-memory cache; set SPONSORSHIP_STATS_TTL to override)."
    )


# QA / test listings to exclude from public stats
_QA_TITLE_PATTERNS = (
    r"test\s*-\s*do\s+not\s+apply",
    r"^\s*test\s+job\s*$",
    r"qa\s+only\s*-\s*do\s+not\s+apply",
)

_AU_STATE_ALIASES = {
    "nsw": "NSW",
    "new south wales": "NSW",
    "vic": "VIC",
    "victoria": "VIC",
    "qld": "QLD",
    "queensland": "QLD",
    "wa": "WA",
    "western australia": "WA",
    "sa": "SA",
    "south australia": "SA",
    "tas": "TAS",
    "tasmania": "TAS",
    "act": "ACT",
    "australian capital territory": "ACT",
    "nt": "NT",
    "northern territory": "NT",
}

_KENYA_MARKERS = ("kenya", "nairobi", "mombasa", "kisumu", "nakuru")

_STRONG_SPONSOR = (
    "visa sponsorship available",
    "will sponsor",
    "we sponsor",
    "sponsorship available",
    "employer sponsorship",
    "tss visa",
    "482 visa",
    "subclass 482",
    "subclass 186",
    "nomination supported",
)

_MEDIUM_SPONSOR = (
    "visa sponsorship",
    "sponsorship",
    "sponsor your visa",
    "eligible for sponsorship",
    "relocation and visa",
    "work visa",
    "migration support",
)

_NEGATIVE_SPONSOR = (
    "no sponsorship",
    "not able to sponsor",
    "unable to sponsor",
    "cannot sponsor",
    "can't sponsor",
    "will not sponsor",
    "without sponsorship",
    "no visa sponsorship",
)

_ONSHORE_MARKERS = (
    "onshore only",
    "must be in australia",
    "located in australia",
    "australian citizen",
    "australian citizens",
    "citizen or permanent resident",
    "pr holder",
    "permanent resident only",
    "unrestricted work rights",
    "full working rights in australia",
    "must have work rights",
    "local candidates only",
    "right to work in australia",
)


def _table_columns(db) -> set:
    rows = db.execute("PRAGMA table_info(jobs)").fetchall()
    return {r[1] for r in rows}


def _is_qa_title(title: str) -> bool:
    t = (title or "").strip().lower()
    if not t:
        return False
    for pat in _QA_TITLE_PATTERNS:
        if re.search(pat, t, re.I):
            return True
    return False


def live_jobs_where_sql(now_iso: str) -> Tuple[str, List[Any]]:
    """SQL WHERE clause for active, non-expired jobs (caller adds QA filter in Python)."""
    return (
        "is_active = 1 AND (expires_at IS NULL OR expires_at > ?)",
        [now_iso],
    )


def fetch_live_job_rows(db) -> List[Dict[str, Any]]:
    """Load live jobs with public fields only (no employer_id / internal ids in output)."""
    cols_in_db = _table_columns(db)
    wanted = [
        "id",
        "title",
        "company",
        "location",
        "description",
        "category",
        "search_summary",
        "selling_points",
        "work_arrangement",
        "work_type",
    ]
    optional = [
        "sponsorship_likelihood",
        "sponsorship_score",
        "likelihood_score",
        "onshore_only",
        "country",
        "state",
        "region",
    ]
    select_cols = [c for c in wanted + optional if c in cols_in_db]
    if not select_cols:
        return []

    now = datetime.datetime.utcnow().isoformat()
    where, params = live_jobs_where_sql(now)
    sql = f"SELECT {', '.join(select_cols)} FROM jobs WHERE {where}"
    rows = db.execute(sql, params).fetchall()
    jobs = []
    for row in rows:
        job = dict(row)
        if _is_qa_title(job.get("title", "")):
            continue
        jobs.append(job)
    return jobs


def _job_text_blob(job: Dict[str, Any]) -> str:
    parts = [
        job.get("title") or "",
        job.get("description") or "",
        job.get("search_summary") or "",
    ]
    sp = job.get("selling_points")
    if sp:
        try:
            if isinstance(sp, str) and sp.strip().startswith("["):
                parts.append(" ".join(json.loads(sp)))
            else:
                parts.append(str(sp))
        except (json.JSONDecodeError, TypeError):
            parts.append(str(sp))
    return " ".join(parts).lower()


def likelihood_from_text(text: str) -> Optional[int]:
    """
    Return 0–100 sponsorship likelihood, or None if listing has no sponsorship signal.
    """
    if not text or not text.strip():
        return None
    if any(n in text for n in _NEGATIVE_SPONSOR):
        return 0
    sponsored_signal = any(
        s in text for s in _STRONG_SPONSOR + _MEDIUM_SPONSOR + ("visa", "sponsor", "sponsorship")
    )
    if not sponsored_signal:
        return None

    score = 35
    if any(s in text for s in _STRONG_SPONSOR):
        score = 90
    elif "visa sponsorship" in text or "sponsorship available" in text:
        score = 75
    elif "sponsorship" in text or "sponsor" in text:
        score = 60
    elif "visa" in text:
        score = 40
    if "may sponsor" in text or "consider sponsorship" in text:
        score = min(score, 60)
    if "case-by-case" in text or "case by case" in text:
        score = min(score, 40)
    return max(0, min(100, score))


def get_likelihood(job: Dict[str, Any], cols: Optional[set] = None) -> Optional[int]:
    """Prefer stored likelihood columns; else derive from text."""
    for key in ("sponsorship_likelihood", "sponsorship_score", "likelihood_score"):
        if cols and key not in cols:
            continue
        val = job.get(key)
        if val is None or val == "":
            continue
        try:
            n = int(round(float(val)))
            return max(0, min(100, n))
        except (TypeError, ValueError):
            continue
    return likelihood_from_text(_job_text_blob(job))


def likelihood_tier(score: Optional[int]) -> str:
    if score is None:
        return "unrated"
    if score >= 90:
        return "90"
    if score >= 75:
        return "75"
    if score >= 60:
        return "60"
    if score >= 40:
        return "40"
    if score >= 20:
        return "20"
    return "0"


def is_onshore_only(job: Dict[str, Any], cols: Optional[set] = None) -> bool:
    if cols and "onshore_only" in cols:
        flag = job.get("onshore_only")
        if flag is not None and str(flag).lower() in ("1", "true", "yes"):
            return True
    text = _job_text_blob(job)
    return any(m in text for m in _ONSHORE_MARKERS)


def parse_country(job: Dict[str, Any]) -> str:
    """Resolve country bucket for geography breakdown."""
    country_field = (job.get("country") or "").strip()
    if country_field:
        cl = country_field.lower()
        if "australia" in cl or cl in ("au", "aus"):
            return "Australia"
        if "kenya" in cl:
            return "Kenya"
        return country_field.title()

    loc = (job.get("location") or "").lower()
    if any(k in loc for k in _KENYA_MARKERS):
        return "Kenya"
    if "australia" in loc or re.search(r"\b(au|aus)\b", loc):
        return "Australia"
    if "remote" in loc and "australia" not in loc:
        return "Remote / unspecified"
    # Heuristic: Australian state tokens → Australia
    for alias in _AU_STATE_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b", loc):
            return "Australia"
    if loc.strip():
        return "Other"
    return "Unknown"


def parse_australian_state(job: Dict[str, Any]) -> Optional[str]:
    if parse_country(job) != "Australia":
        return None
    state_field = (job.get("state") or job.get("region") or "").strip().lower()
    if state_field:
        for alias, code in _AU_STATE_ALIASES.items():
            if alias in state_field or state_field == code.lower():
                return code
    loc = (job.get("location") or "").lower()
    for alias, code in _AU_STATE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", loc):
            return code
    return "Unspecified"


def demand_score(
    rated_count: int, high_likelihood_count: int, distinct_employers: int
) -> float:
    """
    Transparent demand rank score (higher = more employer sponsorship demand signals):
      score = rated_listings + (2 × high_likelihood_75+) + (5 × distinct_employers)
    """
    return float(rated_count + (2 * high_likelihood_count) + (5 * distinct_employers))


def build_sponsorship_stats(
    jobs: Sequence[Dict[str, Any]],
    generated_at: Optional[datetime.datetime] = None,
) -> Dict[str, Any]:
    generated_at = generated_at or datetime.datetime.utcnow().replace(microsecond=0)
    cols: set = set()
    if jobs:
        cols = set(jobs[0].keys())

    enriched = []
    for job in jobs:
        score = get_likelihood(job, cols)
        enriched.append(
            {
                "company": (job.get("company") or "Unknown").strip() or "Unknown",
                "category": (job.get("category") or "General").strip() or "General",
                "likelihood": score,
                "tier": likelihood_tier(score),
                "onshore_only": is_onshore_only(job, cols),
                "country": parse_country(job),
                "au_state": parse_australian_state(job),
            }
        )

    total = len(enriched)
    rated = [e for e in enriched if e["likelihood"] is not None]
    unrated = total - len(rated)
    high = [e for e in rated if e["likelihood"] >= 75]
    high_pct = round(100.0 * len(high) / total, 1) if total else 0.0
    employers = {e["company"].lower() for e in enriched if e["company"] != "Unknown"}
    onshore_count = sum(1 for e in enriched if e["onshore_only"])

    tier_keys = ("90", "75", "60", "40", "20", "0", "unrated")
    tier_counts = {k: 0 for k in tier_keys}
    for e in enriched:
        tier_counts[e["tier"]] += 1
    tier_breakdown = []
    for key in tier_keys:
        cnt = tier_counts[key]
        tier_breakdown.append(
            {
                "tier": key,
                "label": "Unrated" if key == "unrated" else f"{key}%+",
                "count": cnt,
                "pct_of_live_jobs": round(100.0 * cnt / total, 1) if total else 0.0,
            }
        )

    # Category demand
    cat_map: Dict[str, Dict[str, Any]] = {}
    for e in enriched:
        cat = e["category"]
        if cat not in cat_map:
            cat_map[cat] = {
                "category": cat,
                "rated_listings": 0,
                "high_likelihood_count": 0,
                "employers": set(),
                "likelihood_sum": 0,
                "onshore_only_count": 0,
            }
        bucket = cat_map[cat]
        if e["likelihood"] is not None:
            bucket["rated_listings"] += 1
            bucket["likelihood_sum"] += e["likelihood"]
            if e["likelihood"] >= 75:
                bucket["high_likelihood_count"] += 1
        bucket["employers"].add(e["company"].lower())
        if e["onshore_only"]:
            bucket["onshore_only_count"] += 1

    categories = []
    for cat, b in cat_map.items():
        rated_n = b["rated_listings"]
        high_n = b["high_likelihood_count"]
        emp_n = len(b["employers"])
        avg_l = round(b["likelihood_sum"] / rated_n, 1) if rated_n else None
        high_pct_cat = round(100.0 * high_n / rated_n, 1) if rated_n else 0.0
        d_score = demand_score(rated_n, high_n, emp_n)
        categories.append(
            {
                "category": cat,
                "rated_listings": rated_n,
                "high_likelihood_count": high_n,
                "high_likelihood_pct_of_rated": high_pct_cat,
                "distinct_employers": emp_n,
                "avg_likelihood_pct": avg_l,
                "onshore_only_count": b["onshore_only_count"],
                "demand_score": d_score,
            }
        )
    categories.sort(key=lambda x: (-x["demand_score"], -x["rated_listings"], x["category"]))
    for i, row in enumerate(categories, start=1):
        row["demand_rank"] = i

    # Geography
    country_counts: Dict[str, int] = {}
    state_counts: Dict[str, int] = {}
    for e in enriched:
        country_counts[e["country"]] = country_counts.get(e["country"], 0) + 1
        if e["country"] == "Australia" and e["au_state"]:
            st = e["au_state"]
            state_counts[st] = state_counts.get(st, 0) + 1

    geography = {
        "by_country": [
            {
                "country": k,
                "count": v,
                "pct_of_live_jobs": round(100.0 * v / total, 1) if total else 0.0,
            }
            for k, v in sorted(country_counts.items(), key=lambda x: (-x[1], x[0]))
        ],
        "australia_by_state": [
            {
                "state": k,
                "count": v,
                "pct_of_australian_jobs": round(
                    100.0 * v / sum(state_counts.values()), 1
                )
                if state_counts
                else 0.0,
            }
            for k, v in sorted(state_counts.items(), key=lambda x: (-x[1], x[0]))
        ],
    }

    # Top employers
    emp_map: Dict[str, Dict[str, Any]] = {}
    for e in enriched:
        name = e["company"]
        key = name.lower()
        if key not in emp_map:
            emp_map[key] = {
                "company": name,
                "rated_listings": 0,
                "high_likelihood_count": 0,
                "categories": {},
            }
        b = emp_map[key]
        if e["likelihood"] is not None:
            b["rated_listings"] += 1
            if e["likelihood"] >= 75:
                b["high_likelihood_count"] += 1
        b["categories"][e["category"]] = b["categories"].get(e["category"], 0) + 1

    top_employers = []
    for b in emp_map.values():
        if b["rated_listings"] == 0:
            continue
        primary = max(b["categories"].items(), key=lambda x: x[1])[0] if b["categories"] else "General"
        top_employers.append(
            {
                "company": b["company"],
                "rated_listings": b["rated_listings"],
                "high_likelihood_count": b["high_likelihood_count"],
                "primary_category": primary,
            }
        )
    top_employers.sort(
        key=lambda x: (-x["high_likelihood_count"], -x["rated_listings"], x["company"].lower())
    )
    top_employers = top_employers[:25]

    return {
        "generated_at": generated_at.isoformat() + "Z",
        "methodology": {
            "scope": "Live employer-sourced listings on OpenJobs (not the full national labour market).",
            "likelihood_note": (
                "Sponsorship likelihood is an automated estimate from listing wording "
                "(or stored scores when present), not a visa guarantee."
            ),
            "demand_score_formula": (
                "rated_listings + (2 × high_likelihood_75+) + (5 × distinct_employers)"
            ),
            "live_job_filter": (
                "is_active=1, unexpired expires_at, excluding obvious QA test titles."
            ),
        },
        "summary": {
            "total_live_jobs": total,
            "rated_jobs": len(rated),
            "unrated_jobs": unrated,
            "high_likelihood_jobs": len(high),
            "high_likelihood_pct": high_pct,
            "distinct_employers": len(employers),
            "onshore_only_jobs": onshore_count,
        },
        "likelihood_tiers": tier_breakdown,
        "categories_by_demand": categories,
        "geography": geography,
        "top_sponsoring_employers": top_employers,
    }