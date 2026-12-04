"""Security Staff: patrol rounds and incident reports."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

CHECKPOINTS = ("Main gate", "Back gate", "Block A corridor", "Block B corridor", "Parking", "Mess area", "Terrace", "Playground")
RESULTS = ("All clear", "Issue found")
SEVERITIES = ("Minor", "Serious", "Critical")


def _guard(action):
    session.require_roles(("Security Staff",), action)


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _text(value, label, minimum=3, maximum=250):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    return value[:maximum]


def log_round(checkpoint, result, note="") -> int:
    _guard("log patrol rounds")
    if checkpoint not in CHECKPOINTS:
        raise ValidationError("Pick a checkpoint.")
    if result not in RESULTS:
        raise ValidationError("Pick the result of the round.")
    note = " ".join(str(note or "").split())[:200]
    if result == "Issue found" and len(note) < 3:
        raise ValidationError("Say what the issue was.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO patrol_rounds (checkpoint, result, note, done_by) VALUES (?,?,?,?)",
                           (checkpoint, result, note or None, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Patrol", "Round", str(cur.lastrowid), "Success", f"{checkpoint}: {result}.")
    return cur.lastrowid


def list_rounds(limit=100) -> list:
    _guard("view patrol rounds")
    return localise_rows(_rows("SELECT * FROM patrol_rounds ORDER BY round_id DESC LIMIT ?", (int(limit),)), "done_at")


def checkpoints_today() -> list:
    """Each checkpoint with the time of its latest round today (None = still to do)."""
    _guard("view patrol coverage")
    latest = {r["checkpoint"]: r["t"] for r in _rows(
        "SELECT checkpoint, MAX(done_at) AS t FROM patrol_rounds WHERE date(done_at, 'localtime') = date('now', 'localtime') GROUP BY checkpoint")}
    rows = [{"checkpoint": c, "last": latest.get(c)} for c in CHECKPOINTS]
    return localise_rows(rows, "last")


def report_incident(location, severity, description) -> int:
    _guard("report incidents")
    if severity not in SEVERITIES:
        raise ValidationError("Pick a severity.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO incidents (location, severity, description, reported_by) VALUES (?,?,?,?)",
                           (_text(location, "Location", 2, 60), severity, _text(description, "Description"), session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Patrol", "Incident", str(cur.lastrowid), "Success", f"{severity} incident reported.")
    return cur.lastrowid


def resolve_incident(incident_id, action_taken) -> None:
    _guard("resolve incidents")
    incident_id = validate_record_id(incident_id, "Select an incident first.")
    action = _text(action_taken, "Action taken")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE incidents SET status = 'Resolved', action_taken = ?, resolved_at = datetime('now') "
                           "WHERE incident_id = ? AND status = 'Open'", (action, incident_id))
        conn.commit()
    finally:
        conn.close()
    if cur.rowcount != 1:
        raise ValidationError("Only an open incident can be resolved.")
    log_audit("Patrol", "Resolve", str(incident_id), "Success", "Incident resolved.")


def list_incidents(open_only=False, limit=200) -> list:
    _guard("view incidents")
    rows = _rows("SELECT * FROM incidents WHERE (? = 0 OR status = 'Open') ORDER BY incident_id DESC LIMIT ?", (int(open_only), int(limit)))
    return localise_rows(rows, "reported_at", "resolved_at")


def summary() -> dict:
    _guard("view patrol totals")
    cover = checkpoints_today()
    return {"open_incidents": sum(1 for i in list_incidents(open_only=True)),
            "checkpoints_left": sum(1 for c in cover if c["last"] is None), "checkpoints": len(cover)}
