"""Mess Committee (student representatives): menu polls, meetings and anonymous meal comments."""
from datetime import date, datetime

from app.database.db import get_connection
from app.services.mess_service import MEALS
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id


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


def _member(action):
    session.require_roles(session.COMMITTEE_ROLES, action)


def _text(value, label, minimum, maximum):
    value = " ".join(str(value or "").split())
    if not minimum <= len(value) <= maximum:
        raise ValidationError(f"{label} must be {minimum} to {maximum} characters.")
    return value


# ------------------------------------------------------------ polls
def create_poll(question, meal, options) -> int:
    _member("create a menu poll")
    question = _text(question, "Question", 5, 120)
    if meal not in MEALS:
        raise ValidationError("Choose a meal.")
    labels = []
    for o in options:
        o = " ".join(str(o or "").split())
        if o:
            if len(o) > 60:
                raise ValidationError("Each option must be 60 characters or fewer.")
            if o.lower() in [x.lower() for x in labels]:
                raise ValidationError("Options must be different.")
            labels.append(o)
    if not 2 <= len(labels) <= 4:
        raise ValidationError("Give 2 to 4 options.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO menu_polls (question, meal, created_by) VALUES (?, ?, ?)", (question, meal, session.get_user()))
        pid = cur.lastrowid
        conn.executemany("INSERT INTO menu_poll_options (poll_id, label) VALUES (?, ?)", [(pid, o) for o in labels])
        conn.commit()
    finally:
        conn.close()
    log_audit("MenuPoll", "Create", str(pid), "Success", question)
    return pid


def list_polls() -> list:
    _member("view menu polls")
    out = []
    for p in _rows("SELECT * FROM menu_polls ORDER BY (status = 'Open') DESC, poll_id DESC LIMIT 50"):
        p["options"] = _rows("SELECT o.option_id, o.label, COUNT(v.student_id) AS votes FROM menu_poll_options o "
                             "LEFT JOIN menu_poll_votes v ON v.option_id = o.option_id WHERE o.poll_id = ? GROUP BY o.option_id ORDER BY o.option_id",
                             (p["poll_id"],))
        p["total"] = sum(o["votes"] for o in p["options"])
        out.append(p)
    return out


def close_poll(poll_id) -> None:
    _member("close a menu poll")
    poll_id = validate_record_id(poll_id, "Select a poll first.")
    cur = _exec("UPDATE menu_polls SET status = 'Closed', closed_at = datetime('now') WHERE poll_id = ? AND status = 'Open'", (poll_id,))
    if cur.rowcount == 0:
        raise ValidationError("This poll is not open.")
    log_audit("MenuPoll", "Close", str(poll_id), "Success", "Poll closed.")


def open_poll_count() -> int:
    _member("view menu polls")
    return _rows("SELECT COUNT(*) AS n FROM menu_polls WHERE status = 'Open'")[0]["n"]


def open_polls_for_student() -> list:
    session.require_roles(("Student",), "vote in menu polls")
    sid = session.get_student_id()
    out = []
    for p in _rows("SELECT poll_id, question, meal FROM menu_polls WHERE status = 'Open' ORDER BY poll_id DESC"):
        p["options"] = _rows("SELECT option_id, label FROM menu_poll_options WHERE poll_id = ? ORDER BY option_id", (p["poll_id"],))
        voted = _rows("SELECT option_id FROM menu_poll_votes WHERE poll_id = ? AND student_id = ?", (p["poll_id"], sid))
        p["my_option"] = voted[0]["option_id"] if voted else None
        out.append(p)
    return out


def vote(poll_id, option_id) -> None:
    session.require_roles(("Student",), "vote in menu polls")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    poll_id = validate_record_id(poll_id, "Choose a poll first.")
    option_id = validate_record_id(option_id, "Choose an option first.")
    if not _rows("SELECT 1 FROM menu_polls WHERE poll_id = ? AND status = 'Open'", (poll_id,)):
        raise ValidationError("This poll is closed.")
    if not _rows("SELECT 1 FROM menu_poll_options WHERE option_id = ? AND poll_id = ?", (option_id, poll_id)):
        raise ValidationError("Choose one of the listed options.")
    _exec("INSERT INTO menu_poll_votes (poll_id, student_id, option_id) VALUES (?, ?, ?) "
          "ON CONFLICT(poll_id, student_id) DO UPDATE SET option_id = excluded.option_id", (poll_id, sid, option_id))


# ------------------------------------------------------------ meetings
def schedule_meeting(meeting_on, agenda) -> int:
    _member("schedule a committee meeting")
    try:
        day = datetime.strptime(str(meeting_on or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Enter the date as YYYY-MM-DD.")
    if day < date.today():
        raise ValidationError("Choose today or a later date.")
    agenda = _text(agenda, "Agenda", 5, 300)
    cur = _exec("INSERT INTO committee_meetings (meeting_on, agenda, created_by) VALUES (?, ?, ?)", (day.isoformat(), agenda, session.get_user()))
    return cur.lastrowid


def list_meetings() -> list:
    _member("view committee meetings")
    return _rows("SELECT * FROM committee_meetings ORDER BY (status = 'Scheduled') DESC, meeting_on DESC LIMIT 100")


def record_minutes(meeting_id, minutes) -> None:
    _member("record meeting minutes")
    meeting_id = validate_record_id(meeting_id, "Select a meeting first.")
    minutes = _text(minutes, "Minutes", 5, 800)
    cur = _exec("UPDATE committee_meetings SET minutes = ?, status = 'Held' WHERE meeting_id = ? AND status = 'Scheduled'", (minutes, meeting_id))
    if cur.rowcount == 0:
        raise ValidationError("This meeting is not waiting for minutes.")


def cancel_meeting(meeting_id) -> None:
    _member("cancel a committee meeting")
    meeting_id = validate_record_id(meeting_id, "Select a meeting first.")
    cur = _exec("UPDATE committee_meetings SET status = 'Cancelled' WHERE meeting_id = ? AND status = 'Scheduled'", (meeting_id,))
    if cur.rowcount == 0:
        raise ValidationError("This meeting is not scheduled.")


def upcoming_count() -> int:
    _member("view committee meetings")
    return _rows("SELECT COUNT(*) AS n FROM committee_meetings WHERE status = 'Scheduled'")[0]["n"]


# ------------------------------------------------------------ comments
def meal_comments(days=14) -> list:
    """Written meal feedback without student names."""
    _member("read meal comments")
    return _rows("SELECT menu_date, meal, rating, comment FROM meal_feedback WHERE comment IS NOT NULL AND comment != '' "
                 "AND menu_date >= date('now', ?) ORDER BY rating ASC, menu_date DESC LIMIT 200", (f"-{int(days)} days",))
