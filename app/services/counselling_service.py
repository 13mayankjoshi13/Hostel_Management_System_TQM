"""Counselling: students ask for a private session (or the Warden refers them); only the Counsellor sees and runs sessions."""
from datetime import datetime

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

TOPICS = ("Stress or anxiety", "Studies", "Homesickness", "Roommate or social", "Family", "Other")


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _exec(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur
    finally:
        conn.close()


def _text(value, label, minimum, maximum):
    value = " ".join(str(value or "").split())
    if not minimum <= len(value) <= maximum:
        raise ValidationError(f"{label} must be {minimum} to {maximum} characters.")
    return value


def _topic(topic):
    if topic not in TOPICS:
        raise ValidationError("Choose a topic.")
    return topic


def _counsellor(action):
    session.require_roles(session.COUNSELLOR_ROLES, action)


def _insert(student_id, topic, message, source) -> int:
    cur = _exec("INSERT INTO counselling_sessions (student_id, topic, message, source) VALUES (?, ?, ?, ?)",
                (student_id, _topic(topic), message, source))
    log_audit("Counselling", "Request", str(cur.lastrowid), "Success", f"{source} request for a counselling session.")
    return cur.lastrowid


def _me() -> int:
    session.require_roles(("Student",), "ask for a counselling session")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def request_session(topic, message="") -> int:
    sid = _me()
    message = " ".join(str(message or "").split())
    if len(message) > 300:
        raise ValidationError("Keep the message under 300 characters.")
    if _rows("SELECT 1 FROM counselling_sessions WHERE student_id = ? AND status IN ('Requested','Scheduled')", (sid,)):
        raise ValidationError("You already have a session waiting. Cancel it first to make a new request.")
    return _insert(sid, topic, message or "-", "Student")


def my_requests() -> list:
    sid = _me()
    return _rows("SELECT session_id, topic, status, scheduled_at FROM counselling_sessions WHERE student_id = ? "
                 "ORDER BY session_id DESC LIMIT 20", (sid,))


def cancel_request(session_id) -> None:
    sid = _me()
    session_id = validate_record_id(session_id, "Select a request first.")
    cur = _exec("UPDATE counselling_sessions SET status = 'Cancelled' WHERE session_id = ? AND student_id = ? "
                "AND status IN ('Requested','Scheduled')", (session_id, sid))
    if cur.rowcount == 0:
        raise ValidationError("This request can no longer be cancelled.")


def refer(student_id, reason) -> int:
    session.require_roles(("Warden",), "refer a student to the counsellor")
    student_id = validate_record_id(student_id, "Select a student first.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("The selected student does not exist.")
    reason = _text(reason, "Reason", 5, 300)
    if _rows("SELECT 1 FROM counselling_sessions WHERE student_id = ? AND status IN ('Requested','Scheduled')", (student_id,)):
        raise ValidationError("This student already has a session waiting.")
    return _insert(student_id, "Other", reason, "Warden")


def list_sessions(open_only=False) -> list:
    _counsellor("view counselling sessions")
    where = "WHERE c.status IN ('Requested','Scheduled')" if open_only else ""
    return _rows(f"""SELECT c.*, s.name AS student_name FROM counselling_sessions c JOIN students s ON s.student_id = c.student_id
                     {where} ORDER BY (c.status = 'Requested') DESC, c.session_id DESC LIMIT 300""")


def open_count() -> int:
    _counsellor("view counselling sessions")
    return _rows("SELECT COUNT(*) AS n FROM counselling_sessions WHERE status = 'Requested'")[0]["n"]


def _active(session_id, statuses):
    session_id = validate_record_id(session_id, "Select a session first.")
    marks = ",".join("?" * len(statuses))
    rows = _rows(f"SELECT * FROM counselling_sessions WHERE session_id = ? AND status IN ({marks})", (session_id, *statuses))
    if not rows:
        raise ValidationError("This session is not open.")
    return rows[0]


def schedule(session_id, when) -> None:
    _counsellor("schedule a session")
    _active(session_id, ("Requested", "Scheduled"))
    try:
        when_dt = datetime.strptime(" ".join(str(when or "").split()), "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValidationError("Enter the time as YYYY-MM-DD HH:MM.")
    if when_dt < datetime.now():
        raise ValidationError("Choose a time in the future.")
    _exec("UPDATE counselling_sessions SET status = 'Scheduled', scheduled_at = ?, handled_by = ? WHERE session_id = ?",
          (when_dt.strftime("%Y-%m-%d %H:%M"), session.get_user(), int(session_id)))
    log_audit("Counselling", "Schedule", str(session_id), "Success", "Session scheduled.")


def complete(session_id, note) -> None:
    _counsellor("complete a session")
    _active(session_id, ("Scheduled",))
    note = _text(note, "Session note", 5, 500)
    _exec("UPDATE counselling_sessions SET status = 'Completed', session_note = ?, handled_by = ?, completed_at = datetime('now') "
          "WHERE session_id = ?", (note, session.get_user(), int(session_id)))
    log_audit("Counselling", "Complete", str(session_id), "Success", "Session completed.")


def decline(session_id, reason) -> None:
    _counsellor("decline a session")
    _active(session_id, ("Requested",))
    reason = _text(reason, "Reason", 3, 300)
    _exec("UPDATE counselling_sessions SET status = 'Declined', session_note = ?, handled_by = ? WHERE session_id = ?",
          (reason, session.get_user(), int(session_id)))


def trends() -> dict:
    """Anonymous totals: no student names."""
    _counsellor("view wellbeing trends")
    return {
        "by_topic": _rows("SELECT topic, COUNT(*) AS n FROM counselling_sessions GROUP BY topic ORDER BY n DESC"),
        "by_status": {r["status"]: r["n"] for r in _rows("SELECT status, COUNT(*) AS n FROM counselling_sessions GROUP BY status")},
        "by_source": {r["source"]: r["n"] for r in _rows("SELECT source, COUNT(*) AS n FROM counselling_sessions GROUP BY source")},
        "last_30_days": _rows("SELECT COUNT(*) AS n FROM counselling_sessions WHERE created_at >= datetime('now', '-30 days')")[0]["n"],
    }
