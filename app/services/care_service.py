"""Warden's own work: discipline cases, room inspections and welfare follow-ups."""
from datetime import date

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

CASE_CATEGORIES = ("Late return", "Noise or disturbance", "Damage to property", "Ragging", "Prohibited items", "Other")
SEVERITIES = ("Minor", "Major", "Serious")
CASE_ACTIONS = ("Verbal warning", "Written warning", "Parent informed", "Fine recommended", "Referred to administration")
INSPECTION_RESULTS = ("Pass", "Needs follow-up", "Fail")


def _warden(action):
    session.require_roles(("Warden",), action)


def _text(value, label, minimum=5, maximum=500):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    if len(value) > maximum:
        raise ValidationError(f"{label} must be at most {maximum} characters.")
    return value


def _day(value, label, required=True):
    value = str(value or "").strip()
    if not value and not required:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValidationError(f"{label} must be a date like 2026-12-31.")


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _exec(sql, params):
    conn = get_connection()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur
    finally:
        conn.close()


def _student_exists(student_id):
    student_id = validate_record_id(student_id, "Select a student first.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    return student_id


# ------------------------------------------------------------ discipline
def open_case(student_id, category, severity, description) -> int:
    _warden("open discipline cases")
    student_id = _student_exists(student_id)
    if category not in CASE_CATEGORIES:
        raise ValidationError("Pick a category.")
    if severity not in SEVERITIES:
        raise ValidationError("Pick a severity.")
    description = _text(description, "Description")
    cur = _exec("INSERT INTO discipline_cases (student_id, category, severity, description, opened_by) VALUES (?,?,?,?,?)",
                (student_id, category, severity, description, session.get_user()))
    log_audit("Discipline", "Open", str(cur.lastrowid), "Success", f"{severity} case opened ({category}).")
    return cur.lastrowid


def close_case(case_id, action_taken) -> None:
    _warden("close discipline cases")
    case_id = validate_record_id(case_id, "Select a case first.")
    if action_taken not in CASE_ACTIONS:
        raise ValidationError("Pick the action taken.")
    row = _rows("SELECT status FROM discipline_cases WHERE case_id = ?", (case_id,))
    if not row:
        raise ValidationError("That case does not exist.")
    if row[0]["status"] == "Closed":
        raise ValidationError("That case is already closed.")
    _exec("UPDATE discipline_cases SET status = 'Closed', action_taken = ?, closed_at = datetime('now') WHERE case_id = ?",
          (action_taken, case_id))
    log_audit("Discipline", "Close", str(case_id), "Success", f"Case closed: {action_taken}.")


def list_cases(open_only: bool = False) -> list:
    _warden("view discipline cases")
    rows = _rows("""SELECT d.case_id, s.name AS student_name, d.category, d.severity, d.description, d.action_taken,
                           d.status, d.created_at,
                           (SELECT COUNT(*) FROM discipline_cases x WHERE x.student_id = d.student_id) AS total_for_student
                    FROM discipline_cases d JOIN students s ON s.student_id = d.student_id
                    WHERE (? = 0 OR d.status = 'Open') ORDER BY d.case_id DESC""", (int(open_only),))
    return localise_rows(rows, "created_at")


# ------------------------------------------------------------ inspections
def record_inspection(room_id, inspected_on, cleanliness, issues, result) -> int:
    _warden("record room inspections")
    room_id = validate_record_id(room_id, "Select a room first.")
    if not _rows("SELECT 1 FROM rooms WHERE room_id = ?", (room_id,)):
        raise ValidationError("That room does not exist.")
    day = _day(inspected_on, "Inspection date")
    if day > date.today().isoformat():
        raise ValidationError("An inspection cannot be dated in the future.")
    try:
        cleanliness = int(cleanliness)
    except (TypeError, ValueError):
        raise ValidationError("Cleanliness must be a number from 1 to 5.")
    if not 1 <= cleanliness <= 5:
        raise ValidationError("Cleanliness must be a number from 1 to 5.")
    if result not in INSPECTION_RESULTS:
        raise ValidationError("Pick a result.")
    issues = " ".join(str(issues or "").split())[:300]
    if result != "Pass" and len(issues) < 5:
        raise ValidationError("Describe the issues when the room does not pass.")
    cur = _exec("INSERT INTO room_inspections (room_id, inspected_on, cleanliness, issues, result, inspected_by) VALUES (?,?,?,?,?,?)",
                (room_id, day, cleanliness, issues, result, session.get_user()))
    log_audit("Inspection", "Record", str(cur.lastrowid), "Success", f"Room inspection: {result}.")
    return cur.lastrowid


def list_inspections(limit: int = 200) -> list:
    _warden("view room inspections")
    return _rows("""SELECT i.inspection_id, r.room_number, i.inspected_on, i.cleanliness, i.issues, i.result
                    FROM room_inspections i JOIN rooms r ON r.room_id = i.room_id
                    ORDER BY i.inspected_on DESC, i.inspection_id DESC LIMIT ?""", (int(limit),))


def rooms_not_inspected(days: int = 14) -> list:
    """Occupied rooms with no inspection in the last `days` days."""
    _warden("view room inspections")
    return _rows("""SELECT r.room_id, r.room_number FROM rooms r
                    WHERE EXISTS (SELECT 1 FROM allocations a WHERE a.room_id = r.room_id AND a.status = 'Active')
                    AND NOT EXISTS (SELECT 1 FROM room_inspections i WHERE i.room_id = r.room_id
                                    AND i.inspected_on >= date('now', ?))
                    ORDER BY r.room_number""", (f"-{int(days)} days",))


# ------------------------------------------------------------ welfare
def add_note(student_id, note, follow_up_date="") -> int:
    _warden("add welfare notes")
    student_id = _student_exists(student_id)
    note = _text(note, "Note")
    follow = _day(follow_up_date, "Follow-up date", required=False)
    cur = _exec("INSERT INTO welfare_notes (student_id, note, follow_up_date, created_by) VALUES (?,?,?,?)",
                (student_id, note, follow, session.get_user()))
    log_audit("Welfare", "Add", str(cur.lastrowid), "Success", "Welfare note added.")
    return cur.lastrowid


def mark_note_done(note_id) -> None:
    _warden("update welfare notes")
    note_id = validate_record_id(note_id, "Select a note first.")
    if not _rows("SELECT 1 FROM welfare_notes WHERE note_id = ?", (note_id,)):
        raise ValidationError("That note does not exist.")
    _exec("UPDATE welfare_notes SET status = 'Done' WHERE note_id = ?", (note_id,))
    log_audit("Welfare", "Done", str(note_id), "Success", "Welfare follow-up done.")


def list_notes(open_only: bool = False) -> list:
    _warden("view welfare notes")
    rows = _rows("""SELECT n.note_id, s.name AS student_name, n.note, n.follow_up_date, n.status, n.created_at
                    FROM welfare_notes n JOIN students s ON s.student_id = n.student_id
                    WHERE (? = 0 OR n.status = 'Open')
                    ORDER BY (n.status = 'Done'), COALESCE(n.follow_up_date, '9999'), n.note_id DESC""", (int(open_only),))
    today = date.today().isoformat()
    for r in rows:
        r["due"] = r["status"] == "Open" and bool(r["follow_up_date"]) and r["follow_up_date"] <= today
    return localise_rows(rows, "created_at")


def summary() -> dict:
    _warden("view the care summary")
    cases = list_cases()
    notes = list_notes()
    return {"open_cases": sum(1 for c in cases if c["status"] == "Open"),
            "serious_open": sum(1 for c in cases if c["status"] == "Open" and c["severity"] == "Serious"),
            "followups_due": sum(1 for n in notes if n["due"]),
            "uninspected": len(rooms_not_inspected())}
