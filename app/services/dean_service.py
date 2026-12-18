"""Head Warden / Chief Warden: hostel-wide overview, staff review and decisions on matters the Warden escalates."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

KINDS = ("Discipline case", "Fine waiver", "Policy exception", "Other")


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _one(sql, params=()):
    return _rows(sql, params)[0]["n"]


def _dean(action):
    session.require_roles(session.DEAN_ROLES, action)


def _text(value, label, minimum, maximum):
    value = " ".join(str(value or "").split())
    if not minimum <= len(value) <= maximum:
        raise ValidationError(f"{label} must be {minimum} to {maximum} characters.")
    return value


def escalate(kind, title, details, case_id=None) -> int:
    session.require_roles(("Warden",), "escalate to the Head Warden")
    if kind not in KINDS:
        raise ValidationError("Choose what kind of matter this is.")
    title, details = _text(title, "Title", 3, 80), _text(details, "Details", 5, 500)
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO escalations (kind, title, details, case_id, raised_by) VALUES (?, ?, ?, ?, ?)",
                           (kind, title, details, case_id, session.get_user()))
        conn.commit()
        log_audit("Escalation", "Create", str(cur.lastrowid), "Success", f"Escalated to the Head Warden: {title}.")
        return cur.lastrowid
    finally:
        conn.close()


def list_escalations(open_only=False) -> list:
    _dean("view escalations")
    where = "WHERE status = 'Open'" if open_only else ""
    return _rows(f"SELECT * FROM escalations {where} ORDER BY (status = 'Open') DESC, escalation_id DESC LIMIT 300")


def open_count() -> int:
    _dean("view escalations")
    return _one("SELECT COUNT(*) AS n FROM escalations WHERE status = 'Open'")


def decide(escalation_id, decision, note) -> None:
    _dean("decide on escalations")
    escalation_id = validate_record_id(escalation_id, "Select an escalation first.")
    status = {"Approve": "Approved", "Reject": "Rejected", "Return": "Returned"}.get(decision)
    if status is None:
        raise ValidationError("Choose Approve, Reject or Return.")
    note = _text(note, "Decision note", 3, 300)
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE escalations SET status = ?, decision_note = ?, decided_by = ?, decided_at = datetime('now') "
                           "WHERE escalation_id = ? AND status = 'Open'", (status, note, session.get_user(), escalation_id))
        conn.commit()
        if cur.rowcount == 0:
            raise ValidationError("This matter has already been decided.")
        log_audit("Escalation", "Decide", str(escalation_id), "Success", f"{status}: {note}")
    finally:
        conn.close()


def overview() -> dict:
    _dean("view the hostel overview")
    cap = _one("SELECT COALESCE(SUM(capacity), 0) AS n FROM rooms")
    used = _one("SELECT COUNT(*) AS n FROM allocations WHERE status = 'Active'")
    return {
        "students": _one("SELECT COUNT(*) AS n FROM students"),
        "capacity": cap, "occupied": used,
        "occupancy": round(100 * used / cap) if cap else 0,
        "open_complaints": _one("SELECT COUNT(*) AS n FROM complaints WHERE status != 'Resolved'"),
        "open_cases": _one("SELECT COUNT(*) AS n FROM discipline_cases WHERE status = 'Open'"),
        "open_incidents": _one("SELECT COUNT(*) AS n FROM incidents WHERE status = 'Open'"),
        "unpaid_paise": _one("SELECT COALESCE((SELECT SUM(amount_paise) FROM fee_charges WHERE status = 'Unpaid'), 0) "
                              "+ COALESCE((SELECT SUM(amount_paise) FROM fines WHERE status = 'Unpaid'), 0) AS n"),
        "out_now": _one("SELECT COUNT(*) AS n FROM outings WHERE status = 'Out'"),
        "pending_checkouts": _one("SELECT COUNT(*) AS n FROM checkouts WHERE status = 'Requested'"),
        "escalations": _one("SELECT COUNT(*) AS n FROM escalations WHERE status = 'Open'"),
    }


def staff_review() -> list:
    """Complaints handled per assignee over the last 30 days."""
    _dean("review staff performance")
    return _rows("""
        SELECT COALESCE(assigned_to, 'Unassigned') AS who,
               COUNT(*) AS total,
               SUM(status = 'Resolved') AS resolved,
               ROUND(AVG(CASE WHEN resolved_at IS NOT NULL
                    THEN (julianday(resolved_at) - julianday(created_at)) * 24 END), 1) AS avg_hours
        FROM complaints WHERE created_at >= datetime('now', '-30 days')
        GROUP BY who ORDER BY total DESC""")
