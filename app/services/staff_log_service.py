"""Shift log: each specialist role records its own issues and follow-ups; wardens and admins can read all."""
import sqlite3

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit, log_error
from app.utils.validation import ValidationError

KINDS = {
    "Mess Staff": ("Stock shortage", "Food wastage", "Hygiene check", "Meal delayed", "Equipment fault"),
    "Maintenance Staff": ("Parts needed", "Safety hazard", "Scheduled repair", "Vendor call", "Equipment fault"),
    "Security Staff": ("Incident", "Lost and found", "Patrol round", "Suspicious activity", "Gate fault"),
    "Housekeeping Staff": ("Supplies low", "Pest report", "Deep clean", "Garbage pickup", "Equipment fault"),
}


def kinds_for_role() -> tuple:
    return KINDS.get(session.get_role(), ())


def add_entry(kind: str, details: str) -> None:
    session.require_roles(tuple(KINDS), "write shift log entries")
    if kind not in kinds_for_role():
        raise ValidationError("Choose a type from the list.")
    details = " ".join((details or "").split())
    if len(details) < 5:
        raise ValidationError("Describe it in at least 5 characters.")
    if len(details) > 300:
        raise ValidationError("The description must be 300 characters or fewer.")
    conn = get_connection()
    try:
        conn.execute("INSERT INTO staff_log (role, kind, details, created_by) VALUES (?, ?, ?, ?)",
                     (session.get_role(), kind, details, session.get_user()))
        conn.commit()
        log_audit("ShiftLog", "Add", kind, "Success", "Entry added.")
    except sqlite3.Error as exc:
        log_error("ShiftLog", "DatabaseError", "High", "add_entry", status="Open", message_reference=str(exc))
        raise ValidationError("Could not save the entry due to a database error.")
    finally:
        conn.close()


def mark_done(log_id) -> None:
    session.require_roles(tuple(KINDS), "close shift log entries")
    conn = get_connection()
    try:
        conn.execute("UPDATE staff_log SET status = 'Done', done_at = datetime('now') WHERE log_id = ? AND role = ?",
                     (int(log_id), session.get_role()))
        conn.commit()
        log_audit("ShiftLog", "Done", str(log_id), "Success", "Entry closed.")
    except sqlite3.Error as exc:
        log_error("ShiftLog", "DatabaseError", "High", "mark_done", status="Open", message_reference=str(exc))
        raise ValidationError("Could not update the entry due to a database error.")
    finally:
        conn.close()


def list_entries(open_only: bool = False, limit: int = 200) -> list:
    """Own role's entries for specialists; every role's for wardens and admins."""
    session.require_roles(session.WARDEN_ROLES + tuple(KINDS), "view the shift log")
    sql = "SELECT log_id, role, kind, details, status, created_by, created_at FROM staff_log WHERE 1=1"
    args = []
    if session.get_role() in KINDS:
        sql += " AND role = ?"
        args.append(session.get_role())
    if open_only:
        sql += " AND status = 'Open'"
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql + " ORDER BY log_id DESC LIMIT ?", (*args, int(limit)))]
    finally:
        conn.close()


def open_count() -> int:
    return len(list_entries(open_only=True))


def current_shift():
    """The signed-in specialist's running shift, or None."""
    session.require_roles(tuple(KINDS), "view shifts")
    conn = get_connection()
    try:
        row = conn.execute("SELECT shift_id, started_at FROM staff_shifts WHERE username = ? AND ended_at IS NULL "
                           "ORDER BY shift_id DESC LIMIT 1", (session.get_user(),)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def start_shift() -> None:
    session.require_roles(tuple(KINDS), "start a shift")
    if current_shift():
        raise ValidationError("A shift is already running.")
    conn = get_connection()
    try:
        conn.execute("INSERT INTO staff_shifts (role, username) VALUES (?, ?)", (session.get_role(), session.get_user()))
        conn.commit()
        log_audit("ShiftLog", "StartShift", session.get_user(), "Success", "Shift started.")
    except sqlite3.Error as exc:
        log_error("ShiftLog", "DatabaseError", "High", "start_shift", status="Open", message_reference=str(exc))
        raise ValidationError("Could not start the shift due to a database error.")
    finally:
        conn.close()


def end_shift(handover: str = "") -> None:
    session.require_roles(tuple(KINDS), "end a shift")
    shift = current_shift()
    if not shift:
        raise ValidationError("No shift is running.")
    handover = " ".join((handover or "").split())[:300]
    conn = get_connection()
    try:
        conn.execute("UPDATE staff_shifts SET ended_at = datetime('now', 'localtime'), handover = ? WHERE shift_id = ?",
                     (handover or None, shift["shift_id"]))
        conn.commit()
        log_audit("ShiftLog", "EndShift", session.get_user(), "Success", "Shift ended.")
    except sqlite3.Error as exc:
        log_error("ShiftLog", "DatabaseError", "High", "end_shift", status="Open", message_reference=str(exc))
        raise ValidationError("Could not end the shift due to a database error.")
    finally:
        conn.close()


def list_shifts(limit: int = 30) -> list:
    """Own shifts for specialists; everyone's for wardens and admins."""
    session.require_roles(session.WARDEN_ROLES + tuple(KINDS), "view shifts")
    sql = "SELECT shift_id, role, username, started_at, ended_at, handover FROM staff_shifts"
    args = []
    if session.get_role() in KINDS:
        sql += " WHERE username = ?"
        args.append(session.get_user())
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql + " ORDER BY shift_id DESC LIMIT ?", (*args, int(limit)))]
    finally:
        conn.close()
