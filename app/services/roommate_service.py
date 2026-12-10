"""Roommate concerns: a student raises a private concern about their shared room; only the Warden sees and answers it."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

TOPICS = ("Noise", "Cleanliness", "Belongings", "Sleep and study hours", "Guests", "Behaviour", "Other")
STATUSES = ("Acknowledged", "Resolved")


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


def _my_id() -> int:
    session.require_roles(("Student",), "use roommate concerns")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def _warden(action):
    session.require_roles(("Warden",), action)


# ------------------------------------------------------------ student
def raise_concern(topic, details) -> int:
    sid = _my_id()
    if topic not in TOPICS:
        raise ValidationError("Choose a topic.")
    details = " ".join(str(details or "").split())
    if len(details) < 10:
        raise ValidationError("Describe the concern in at least 10 characters.")
    room = _rows("SELECT a.room_id FROM allocations a WHERE a.student_id = ? AND a.status = 'Active'", (sid,))
    if not room:
        raise ValidationError("You do not have a room yet.")
    room_id = room[0]["room_id"]
    if not _rows("SELECT 1 FROM allocations WHERE room_id = ? AND status = 'Active' AND student_id != ?", (room_id, sid)):
        raise ValidationError("You have no roommate at the moment.")
    if len(_rows("SELECT 1 FROM roommate_concerns WHERE student_id = ? AND status IN ('Open','Acknowledged')", (sid,))) >= 3:
        raise ValidationError("You already have 3 concerns that are not resolved. Wait for the Warden to respond.")
    cur = _exec("INSERT INTO roommate_concerns (student_id, room_id, topic, details) VALUES (?,?,?,?)", (sid, room_id, topic, details[:400]))
    log_audit("Roommate", "Raise", str(cur.lastrowid), "Success", f"Concern raised: {topic}.")
    return cur.lastrowid


def withdraw(concern_id) -> None:
    sid = _my_id()
    concern_id = validate_record_id(concern_id, "Select a concern first.")
    cur = _exec("UPDATE roommate_concerns SET status = 'Withdrawn', decided_at = datetime('now') "
                "WHERE concern_id = ? AND student_id = ? AND status IN ('Open','Acknowledged')", (concern_id, sid))
    if cur.rowcount != 1:
        raise ValidationError("Only your own unresolved concern can be withdrawn.")


def my_concerns() -> list:
    sid = _my_id()
    rows = _rows("""SELECT c.concern_id, r.room_number, c.topic, c.details, c.status, c.warden_note, c.created_at
                    FROM roommate_concerns c JOIN rooms r ON r.room_id = c.room_id WHERE c.student_id = ? ORDER BY c.concern_id DESC""", (sid,))
    return localise_rows(rows, "created_at")


# ------------------------------------------------------------ warden
def list_concerns(unresolved_only=True) -> list:
    _warden("view roommate concerns")
    rows = _rows("""SELECT c.concern_id, s.name AS student_name, r.room_number, c.topic, c.details, c.status, c.warden_note, c.created_at,
                           (SELECT group_concat(s2.name, ', ') FROM allocations a2 JOIN students s2 ON s2.student_id = a2.student_id
                            WHERE a2.room_id = c.room_id AND a2.status = 'Active' AND a2.student_id != c.student_id) AS roommates
                    FROM roommate_concerns c JOIN students s ON s.student_id = c.student_id JOIN rooms r ON r.room_id = c.room_id
                    WHERE (? = 0 OR c.status IN ('Open','Acknowledged')) AND c.status != 'Withdrawn'
                    ORDER BY (c.status = 'Open') DESC, c.concern_id DESC""", (int(unresolved_only),))
    return localise_rows(rows, "created_at")


def respond(concern_id, status, note) -> None:
    _warden("respond to roommate concerns")
    concern_id = validate_record_id(concern_id, "Select a concern first.")
    if status not in STATUSES:
        raise ValidationError("Choose Acknowledged or Resolved.")
    note = " ".join(str(note or "").split())
    if len(note) < 5:
        raise ValidationError("Write a short note for the student (at least 5 characters).")
    cur = _exec("UPDATE roommate_concerns SET status = ?, warden_note = ?, decided_at = datetime('now') "
                "WHERE concern_id = ? AND status IN ('Open','Acknowledged')", (status, note[:300], concern_id))
    if cur.rowcount != 1:
        raise ValidationError("That concern is already closed.")
    log_audit("Roommate", status, str(concern_id), "Success", "Warden responded to a roommate concern.")


def open_count() -> int:
    _warden("count roommate concerns")
    return _rows("SELECT COUNT(*) AS n FROM roommate_concerns WHERE status = 'Open'")[0]["n"]
