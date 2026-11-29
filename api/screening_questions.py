"""Employer-defined screening questions (max 5 per job)."""
from __future__ import annotations

import json

MAX_QUESTIONS = 5
VALID_KINDS = frozenset({"yes_no", "choice"})


def normalize_questions(raw: list | None) -> list[dict]:
    if not raw or not isinstance(raw, list):
        return []
    out = []
    for i, item in enumerate(raw[:MAX_QUESTIONS]):
        if not isinstance(item, dict):
            continue
        prompt = (item.get("prompt") or item.get("text") or "").strip()
        if not prompt:
            continue
        kind = (item.get("kind") or item.get("type") or "yes_no").strip().lower()
        if kind not in VALID_KINDS:
            kind = "yes_no"
        choices = item.get("choices") or []
        if kind == "choice":
            if not isinstance(choices, list):
                choices = []
            choices = [str(c).strip() for c in choices if str(c).strip()][:12]
            if len(choices) < 2:
                continue
        else:
            choices = ["yes", "no"]
        out.append(
            {
                "sort_order": i,
                "prompt": prompt[:500],
                "kind": kind,
                "choices": choices,
            }
        )
    return out


def row_to_public(row) -> dict:
    choices = row["choices"]
    if choices:
        try:
            choices = json.loads(choices)
        except (TypeError, json.JSONDecodeError):
            choices = []
    return {
        "id": row["id"],
        "job_id": row["job_id"],
        "sort_order": row["sort_order"],
        "prompt": row["prompt"],
        "kind": row["kind"],
        "choices": choices,
    }


def validate_answers(db, job_id: int, answers: dict | list | None) -> tuple[bool, str, list[tuple[int, str]]]:
    """Return (ok, error_message, [(question_id, answer), ...])."""
    rows = db.execute(
        "SELECT id, kind, choices FROM job_screening_questions WHERE job_id = ? ORDER BY sort_order, id",
        (job_id,),
    ).fetchall()
    if not rows:
        return True, "", []
    by_id = {r["id"]: r for r in rows}
    parsed: dict[int, str] = {}
    if isinstance(answers, dict):
        for k, v in answers.items():
            try:
                parsed[int(k)] = str(v).strip()
            except (TypeError, ValueError):
                return False, "Invalid screening answer", []
    elif isinstance(answers, list):
        for item in answers:
            if not isinstance(item, dict):
                continue
            qid = item.get("question_id")
            try:
                parsed[int(qid)] = str(item.get("answer", "")).strip()
            except (TypeError, ValueError):
                continue
    else:
        return False, "Screening answers required for this job", []
    out: list[tuple[int, str]] = []
    for r in rows:
        qid = r["id"]
        if qid not in parsed or not parsed[qid]:
            return False, f"Answer required: {r['prompt']}", []
        ans = parsed[qid]
        kind = r["kind"]
        if kind == "yes_no":
            low = ans.lower()
            if low not in ("yes", "no"):
                return False, "Answer must be yes or no", []
            ans = low
        else:
            try:
                choices = json.loads(r["choices"] or "[]")
            except json.JSONDecodeError:
                choices = []
            if ans not in choices:
                return False, "Invalid choice for screening question", []
        out.append((qid, ans))
    return True, "", out