"""Direct sponsor slots — CRUD, public selection, aggregated metrics."""
from __future__ import annotations

import datetime
from flask import jsonify, request

VALID_SLOT_TYPES = frozenset(
    {"featured_employer", "search_infeed", "visa_job_banner"},
)

def _now_iso() -> str:
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def _parse_date(value: str | None) -> str | None:
    if not value or not str(value).strip():
        return None
    return str(value).strip()[:10]


def _sponsor_row_to_public(row) -> dict:
    d = dict(row)
    for k in ("impressions", "clicks"):
        d.pop(k, None)
    d["active"] = bool(d.get("active"))
    return d


def _sponsor_row_admin(row) -> dict:
    d = dict(row)
    d["active"] = bool(d.get("active"))
    return d


def pick_active_sponsor(db, slot_type: str, *, country=None, industry=None):
    """Return one active sponsor for the slot, or None."""
    if slot_type not in VALID_SLOT_TYPES:
        return None
    today = _parse_date(_now_iso())
    sql = """
        SELECT * FROM sponsors
        WHERE active = 1 AND slot_type = ?
          AND (start_date IS NULL OR start_date <= ?)
          AND (end_date IS NULL OR end_date >= ?)
    """
    params: list = [slot_type, today, today]
    if country:
        sql += " AND (target_country IS NULL OR target_country = '' OR LOWER(target_country) = LOWER(?))"
        params.append(country)
    if industry:
        sql += " AND (target_industry IS NULL OR target_industry = '' OR LOWER(target_industry) = LOWER(?))"
        params.append(industry)
    sql += " ORDER BY id DESC LIMIT 1"
    row = db.execute(sql, params).fetchone()
    return _sponsor_row_to_public(row) if row else None


def list_active_sponsors(db, slot_type: str | None = None, *, country=None, industry=None):
    today = _parse_date(_now_iso())
    sql = """
        SELECT id, name, logo_url, link_url, tagline, slot_type,
               start_date, end_date, active, target_industry, target_country, employer_name
        FROM sponsors
        WHERE active = 1
          AND (start_date IS NULL OR start_date <= ?)
          AND (end_date IS NULL OR end_date >= ?)
    """
    params: list = [today, today]
    if slot_type:
        if slot_type not in VALID_SLOT_TYPES:
            return []
        sql += " AND slot_type = ?"
        params.append(slot_type)
    if country:
        sql += " AND (target_country IS NULL OR target_country = '' OR LOWER(target_country) = LOWER(?))"
        params.append(country)
    if industry:
        sql += " AND (target_industry IS NULL OR target_industry = '' OR LOWER(target_industry) = LOWER(?))"
        params.append(industry)
    sql += " ORDER BY slot_type, id DESC"
    rows = db.execute(sql, params).fetchall()
    return [_sponsor_row_to_public(r) for r in rows]


def record_sponsor_event(db, sponsor_id: int, event: str) -> bool:
    if event not in ("impression", "click"):
        return False
    col = "impressions" if event == "impression" else "clicks"
    cur = db.execute(
        f"UPDATE sponsors SET {col} = {col} + 1, updated_at = ? "
        "WHERE id = ? AND active = 1",
        (_now_iso(), sponsor_id),
    )
    db.commit()
    return cur.rowcount > 0


def register_sponsor_routes(app, *, get_db, require_auth, require_role, limiter):
    """Attach sponsor routes to the Flask app."""

    @app.route("/api/sponsors", methods=["GET"])
    def public_sponsors():
        db = get_db()
        slot = (request.args.get("slot") or "").strip()
        country = (request.args.get("country") or "").strip() or None
        industry = (request.args.get("industry") or "").strip() or None
        if slot:
            one = pick_active_sponsor(db, slot, country=country, industry=industry)
            return jsonify({"sponsor": one})
        return jsonify({"sponsors": list_active_sponsors(db, None, country=country, industry=industry)})

    @app.route("/api/sponsors/events", methods=["POST"])
    @limiter.limit("120 per minute")
    def sponsor_event():
        data = request.get_json(silent=True) or {}
        try:
            sponsor_id = int(data.get("sponsor_id"))
        except (TypeError, ValueError):
            return jsonify({"error": "sponsor_id required"}), 400
        event = (data.get("event") or "").strip().lower()
        if event not in ("impression", "click"):
            return jsonify({"error": "event must be impression or click"}), 400
        db = get_db()
        if not record_sponsor_event(db, sponsor_id, event):
            return jsonify({"error": "Unknown or inactive sponsor"}), 404
        return jsonify({"success": True})

    @app.route("/api/admin/sponsors", methods=["GET"])
    @require_auth
    @require_role("admin")
    def admin_list_sponsors():
        db = get_db()
        rows = db.execute(
            "SELECT * FROM sponsors ORDER BY active DESC, slot_type, id DESC"
        ).fetchall()
        return jsonify({"sponsors": [_sponsor_row_admin(r) for r in rows]})

    @app.route("/api/admin/sponsors/report", methods=["GET"])
    @require_auth
    @require_role("admin")
    def admin_sponsor_report():
        db = get_db()
        rows = db.execute(
            """
            SELECT id, name, slot_type, active, impressions, clicks,
                   start_date, end_date, target_country, target_industry
            FROM sponsors
            ORDER BY impressions DESC, id DESC
            """
        ).fetchall()
        total_imp = sum(r["impressions"] or 0 for r in rows)
        total_clk = sum(r["clicks"] or 0 for r in rows)
        return jsonify(
            {
                "totals": {"impressions": total_imp, "clicks": total_clk},
                "sponsors": [dict(r) for r in rows],
            }
        )

    @app.route("/api/admin/sponsors", methods=["POST"])
    @require_auth
    @require_role("admin")
    def admin_create_sponsor():
        data = request.get_json(silent=True) or {}
        slot = (data.get("slot_type") or "").strip()
        if slot not in VALID_SLOT_TYPES:
            return jsonify({"error": f"slot_type must be one of: {', '.join(sorted(VALID_SLOT_TYPES))}"}), 400
        name = (data.get("name") or "").strip()
        link_url = (data.get("link_url") or "").strip()
        if not name or not link_url:
            return jsonify({"error": "name and link_url are required"}), 400
        db = get_db()
        now = _now_iso()
        db.execute(
            """
            INSERT INTO sponsors (
                name, logo_url, link_url, tagline, slot_type,
                start_date, end_date, active,
                target_industry, target_country, employer_name,
                impressions, clicks, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
            """,
            (
                name,
                (data.get("logo_url") or "").strip() or None,
                link_url,
                (data.get("tagline") or "").strip() or None,
                slot,
                _parse_date(data.get("start_date")) or _parse_date(now),
                _parse_date(data.get("end_date")),
                1 if data.get("active", True) in (True, 1, "1", "true", "yes") else 0,
                (data.get("target_industry") or "").strip() or None,
                (data.get("target_country") or "").strip() or None,
                (data.get("employer_name") or "").strip() or None,
                now,
                now,
            ),
        )
        db.commit()
        sid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        row = db.execute("SELECT * FROM sponsors WHERE id = ?", (sid,)).fetchone()
        return jsonify({"success": True, "sponsor": _sponsor_row_admin(row)}), 201

    @app.route("/api/admin/sponsors/<int:sponsor_id>", methods=["PATCH"])
    @require_auth
    @require_role("admin")
    def admin_update_sponsor(sponsor_id):
        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({"error": "No fields provided"}), 400
        allowed = {
            "name",
            "logo_url",
            "link_url",
            "tagline",
            "slot_type",
            "start_date",
            "end_date",
            "active",
            "target_industry",
            "target_country",
            "employer_name",
        }
        updates = {k: v for k, v in data.items() if k in allowed}
        if "slot_type" in updates and updates["slot_type"] not in VALID_SLOT_TYPES:
            return jsonify({"error": "invalid slot_type"}), 400
        if not updates:
            return jsonify({"error": "No valid fields"}), 400
        if "start_date" in updates:
            updates["start_date"] = _parse_date(updates["start_date"])
        if "end_date" in updates:
            updates["end_date"] = _parse_date(updates["end_date"])
        if "active" in updates:
            updates["active"] = (
                1 if updates["active"] in (True, 1, "1", "true", "yes") else 0
            )
        db = get_db()
        exists = db.execute("SELECT id FROM sponsors WHERE id = ?", (sponsor_id,)).fetchone()
        if not exists:
            return jsonify({"error": "Not found"}), 404
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [_now_iso(), sponsor_id]
        db.execute(
            f"UPDATE sponsors SET {set_clause}, updated_at = ? WHERE id = ?",
            values,
        )
        db.commit()
        row = db.execute("SELECT * FROM sponsors WHERE id = ?", (sponsor_id,)).fetchone()
        return jsonify({"success": True, "sponsor": _sponsor_row_admin(row)})

    @app.route("/api/admin/sponsors/<int:sponsor_id>/deactivate", methods=["POST"])
    @require_auth
    @require_role("admin")
    def admin_deactivate_sponsor(sponsor_id):
        db = get_db()
        cur = db.execute(
            "UPDATE sponsors SET active = 0, updated_at = ? WHERE id = ?",
            (_now_iso(), sponsor_id),
        )
        db.commit()
        if not cur.rowcount:
            return jsonify({"error": "Not found"}), 404
        return jsonify({"success": True})

    @app.route("/api/admin/jobs/<int:job_id>/sponsor-featured", methods=["POST"])
    @require_auth
    @require_role("admin")
    def admin_sponsor_feature_job(job_id):
        data = request.get_json(silent=True) or {}
        featured = 1 if data.get("featured") in (True, "true", 1, "1") else 0
        db = get_db()
        cur = db.execute(
            "UPDATE jobs SET sponsor_featured = ? WHERE id = ?", (featured, job_id)
        )
        db.commit()
        if not cur.rowcount:
            return jsonify({"error": "Not found"}), 404
        return jsonify({"success": True, "sponsor_featured": bool(featured)})