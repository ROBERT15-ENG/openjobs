"""Shared employer application filters, counts, and pagination (SQLite)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from application_stages import EMPLOYER_STAGES, normalize_stage
from employer_applications import employer_row_dict, stage_filter_sql


def _visa_sql_needed() -> str:
    return """(
        (
            LOWER(COALESCE(u.visa_status, '')) LIKE '%sponsor%'
            OR LOWER(COALESCE(u.visa_status, '')) LIKE '%need%visa%'
            OR LOWER(COALESCE(u.visa_status, '')) IN ('requires_sponsorship', 'needs_sponsorship')
        )
        AND LOWER(COALESCE(u.visa_status, '')) NOT IN (
            'citizen', 'permanent', 'permanent_resident', 'pr', 'no_sponsorship',
            'not_required', 'none', 'australian citizen'
        )
        AND NOT (LOWER(COALESCE(u.visa_status, '')) LIKE 'no %'
                 OR LOWER(COALESCE(u.visa_status, '')) LIKE 'not %')
    )"""


@dataclass
class EmployerAppFilters:
    employer_id: int
    job_ids: list[int]
    job_id: int | None = None
    stage: str = "all"
    q: str = ""
    sort: str = "newest"
    location: str = ""
    visa_needed: bool = False
    screening_filters: dict[int, str] = field(default_factory=dict)

    @staticmethod
    def from_request(emp_id: int, job_ids: list[int], args) -> "EmployerAppFilters":
        screening: dict[int, str] = {}
        raw = (args.get("screening") or "").strip()
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    for k, v in parsed.items():
                        try:
                            screening[int(k)] = str(v)
                        except (TypeError, ValueError):
                            pass
            except json.JSONDecodeError:
                pass
        key_iter = args.keys() if hasattr(args, "keys") else ()
        for key in key_iter:
            if key.startswith("screening_"):
                try:
                    qid = int(key.split("_", 1)[1])
                    val = args.get(key)
                    if val:
                        screening[qid] = str(val)
                except (TypeError, ValueError):
                    pass
        job_id = args.get("job_id", type=int)
        return EmployerAppFilters(
            employer_id=emp_id,
            job_ids=job_ids,
            job_id=job_id if job_id and job_id in job_ids else None,
            stage=args.get("stage", args.get("status", "all")),
            q=(args.get("q") or "").strip(),
            sort=args.get("sort", "newest"),
            location=(args.get("location") or "").strip(),
            visa_needed=str(args.get("visa_needed", "")).lower() in ("1", "true", "yes"),
            screening_filters=screening,
        )

    def where_sql(self) -> tuple[str, list]:
        if not self.job_ids:
            return "1=0", []
        ph = ",".join("?" * len(self.job_ids))
        where = f"a.job_id IN ({ph})"
        params: list = list(self.job_ids)
        if self.job_id:
            where += " AND a.job_id = ?"
            params.append(self.job_id)
        frag, extra = stage_filter_sql(self.stage)
        where += frag
        params.extend(extra)
        if self.q:
            like = f"%{self.q.lower()}%"
            where += " AND (LOWER(COALESCE(u.name,'')) LIKE ? OR LOWER(COALESCE(u.email,'')) LIKE ?)"
            params.extend([like, like])
        if self.location:
            loc = f"%{self.location.lower()}%"
            where += (
                " AND (LOWER(COALESCE(u.preferred_location,'')) LIKE ? "
                "OR LOWER(COALESCE(u.county,'')) LIKE ? "
                "OR LOWER(COALESCE(j.location,'')) LIKE ?)"
            )
            params.extend([loc, loc, loc])
        if self.visa_needed:
            where += f" AND {_visa_sql_needed()}"
        for qid, ans in self.screening_filters.items():
            where += """
                AND EXISTS (
                    SELECT 1 FROM application_screening_answers asa
                    WHERE asa.application_id = a.id AND asa.question_id = ?
                      AND LOWER(TRIM(asa.answer)) = LOWER(TRIM(?))
                )
            """
            params.extend([qid, ans])
        return where, params

    def order_sql(self) -> str:
        from employer_applications import sort_clause

        return sort_clause(self.sort)

    def from_clause(self) -> str:
        return """FROM applications a
                  JOIN jobs j ON a.job_id = j.id
                  LEFT JOIN users u ON a.user_id = u.id"""


def stage_counts_sql(db, filters: EmployerAppFilters) -> dict[str, int]:
    where, params = filters.where_sql()
    rows = db.execute(
        f"""SELECT a.status, COUNT(*) AS n {filters.from_clause()}
            WHERE {where} GROUP BY a.status""",
        params,
    ).fetchall()
    counts = {s: 0 for s in EMPLOYER_STAGES}
    for row in rows:
        st = normalize_stage(row["status"])
        if st in counts:
            counts[st] += int(row["n"])
    return counts


def count_matching(db, filters: EmployerAppFilters) -> int:
    where, params = filters.where_sql()
    return db.execute(
        f"SELECT COUNT(*) {filters.from_clause()} WHERE {where}",
        params,
    ).fetchone()[0]


def fetch_applications_page(
    db,
    filters: EmployerAppFilters,
    *,
    limit: int,
    offset: int,
    timezone: str | None = None,
) -> list[dict]:
    where, params = filters.where_sql()
    order = filters.order_sql()
    qry = f"""SELECT a.*, j.title as job_title, j.company, u.name as applicant_name,
                     u.email as applicant_email, u.visa_status, u.preferred_location, u.county
              {filters.from_clause()}
              WHERE {where}
              {order}
              LIMIT ? OFFSET ?"""
    rows = db.execute(qry, params + [limit, offset]).fetchall()
    return [employer_row_dict(r, timezone=timezone) for r in rows]


def select_application_ids(db, filters: EmployerAppFilters) -> list[int]:
    where, params = filters.where_sql()
    rows = db.execute(
        f"SELECT a.id {filters.from_clause()} WHERE {where}",
        params,
    ).fetchall()
    return [int(r["id"]) for r in rows]