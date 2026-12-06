"""Semester room renewal: the Administrator opens a round, students keep or release their room, closing applies the releases."""
from datetime import date, timedelta

from app.database.db import get_connection
from app.services import allocation_service
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

CHOICES = ("Keep", "Release")
MAX_DAYS = 90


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


def _admin(action):
    session.require_roles(("Administrator",), action)


def _open_round():
    rows = _rows("SELECT * FROM renewal_rounds WHERE status = 'Open' ORDER BY round_id DESC LIMIT 1")
    return rows[0] if rows else None


# ------------------------------------------------------------ administrator
def open_round(term, deadline) -> int:
    _admin("open a room renewal round")
    term = " ".join(str(term or "").split())
    if not 3 <= len(term) <= 40:
        raise ValidationError("Term name must be 3 to 40 characters, for example 'Spring 2027'.")
    try:
        day = date.fromisoformat(str(deadline or "").strip())
    except ValueError:
        raise ValidationError("Deadline must be a date like 2027-01-15.")
    if day <= date.today() or day > date.today() + timedelta(days=MAX_DAYS):
        raise ValidationError(f"Deadline must be after today and within {MAX_DAYS} days.")
    if _open_round():
        raise ValidationError("A renewal round is already open. Close it first.")
    cur = _exec("INSERT INTO renewal_rounds (term, deadline, opened_by) VALUES (?,?,?)", (term, day.isoformat(), session.get_user()))
    log_audit("Renewal", "Open", str(cur.lastrowid), "Success", f"Renewal round opened for {term}.")
    return cur.lastrowid


def current_round():
    _admin("view the renewal round")
    return _open_round()


def list_responses(round_id=None) -> list:
    """Every student with an active room: their answer, or None if they have not replied."""
    _admin("view renewal answers")
    if round_id is None:
        r = _open_round() or (_rows("SELECT * FROM renewal_rounds ORDER BY round_id DESC LIMIT 1") or [None])[0]
        if r is None:
            return []
        round_id = r["round_id"]
    return _rows("""SELECT s.student_id, s.name AS student_name, rm.room_number, a.allocation_id, p.choice, p.responded_at
                    FROM allocations a JOIN students s ON s.student_id = a.student_id JOIN rooms rm ON rm.room_id = a.room_id
                    LEFT JOIN renewal_responses p ON p.student_id = s.student_id AND p.round_id = ?
                    WHERE a.status = 'Active' ORDER BY (p.choice IS NULL) DESC, s.name""", (round_id,))


def counts() -> dict:
    _admin("view renewal totals")
    r = _open_round()
    if not r:
        return {"open": False, "keep": 0, "release": 0, "waiting": 0}
    rows = list_responses(r["round_id"])
    return {"open": True, "keep": sum(1 for x in rows if x["choice"] == "Keep"), "release": sum(1 for x in rows if x["choice"] == "Release"),
            "waiting": sum(1 for x in rows if x["choice"] is None)}


def close_round(round_id) -> dict:
    """Close the round and release the rooms of students who chose Release. Students who did not reply keep their rooms."""
    _admin("close the renewal round")
    round_id = validate_record_id(round_id, "Select a round first.")
    r = _rows("SELECT * FROM renewal_rounds WHERE round_id = ? AND status = 'Open'", (round_id,))
    if not r:
        raise ValidationError("Only an open round can be closed.")
    rows = list_responses(round_id)
    released = 0
    for row in rows:
        if row["choice"] == "Release":
            allocation_service.release_allocation(row["allocation_id"])
            released += 1
    _exec("UPDATE renewal_rounds SET status = 'Closed', closed_at = datetime('now'), released_count = ? WHERE round_id = ?", (released, round_id))
    log_audit("Renewal", "Close", str(round_id), "Success", f"{released} room(s) released.")
    return {"released": released, "kept": sum(1 for x in rows if x["choice"] == "Keep"), "no_reply": sum(1 for x in rows if x["choice"] is None)}


def list_rounds() -> list:
    _admin("view renewal history")
    return _rows("SELECT round_id, term, deadline, status, released_count FROM renewal_rounds ORDER BY round_id DESC")


# ------------------------------------------------------------ student and parent
def _my_id() -> int:
    session.require_roles(("Student",), "answer a room renewal")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def my_renewal():
    """The open round with the student's answer, or None when no round is open or they have no room."""
    sid = _my_id()
    r = _open_round()
    if not r or not _rows("SELECT 1 FROM allocations WHERE student_id = ? AND status = 'Active'", (sid,)):
        return None
    mine = _rows("SELECT choice FROM renewal_responses WHERE round_id = ? AND student_id = ?", (r["round_id"], sid))
    return {"term": r["term"], "deadline": r["deadline"], "choice": mine[0]["choice"] if mine else None,
            "closed": r["deadline"] < date.today().isoformat()}


def respond(choice) -> None:
    sid = _my_id()
    if choice not in CHOICES:
        raise ValidationError("Choose Keep or Release.")
    info = my_renewal()
    if info is None:
        raise ValidationError("There is no room renewal open for you.")
    if info["closed"]:
        raise ValidationError("The deadline for this round has passed. Contact the Administrator.")
    r = _open_round()
    _exec("INSERT INTO renewal_responses (round_id, student_id, choice) VALUES (?,?,?) "
          "ON CONFLICT(round_id, student_id) DO UPDATE SET choice = excluded.choice, responded_at = datetime('now')", (r["round_id"], sid, choice))
    log_audit("Renewal", "Respond", str(sid), "Success", f"Student chose {choice}.")


def parent_view(student_id):
    """Used by the parent service: the open round and the child's answer."""
    r = _open_round()
    if not r:
        return None
    mine = _rows("SELECT choice FROM renewal_responses WHERE round_id = ? AND student_id = ?", (r["round_id"], student_id))
    return {"term": r["term"], "deadline": r["deadline"], "choice": mine[0]["choice"] if mine else None}
