"""Room checkout: the student asks to vacate, the Accountant clears dues, the Warden checks the room and keys and releases it."""
from datetime import date, timedelta

from app.database.db import get_connection
from app.services import allocation_service
from app.services.finance_service import rupees
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

MAX_DAYS = 60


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


def _owed(student_id) -> int:
    return _rows("""SELECT COALESCE((SELECT SUM(amount_paise) FROM fee_charges WHERE student_id = ? AND status = 'Unpaid'), 0)
                         + COALESCE((SELECT SUM(amount_paise) FROM fines WHERE student_id = ? AND status = 'Unpaid'), 0) AS n""",
                 (student_id, student_id))[0]["n"]


def _open(checkout_id):
    checkout_id = validate_record_id(checkout_id, "Select a checkout first.")
    rows = _rows("SELECT * FROM checkouts WHERE checkout_id = ? AND status = 'Requested'", (checkout_id,))
    if not rows:
        raise ValidationError("This checkout is not open.")
    return rows[0]


# ------------------------------------------------------------ student
def _me() -> int:
    session.require_roles(("Student",), "request a room checkout")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def request_checkout(vacate_on, reason) -> int:
    sid = _me()
    reason = " ".join(str(reason or "").split())
    if not 3 <= len(reason) <= 200:
        raise ValidationError("Give a reason of 3 to 200 characters.")
    try:
        day = date.fromisoformat(str(vacate_on or "").strip())
    except ValueError:
        raise ValidationError("Vacating date must look like 2027-05-30.")
    if day < date.today() or day > date.today() + timedelta(days=MAX_DAYS):
        raise ValidationError(f"Vacating date must be from today up to {MAX_DAYS} days ahead.")
    if not _rows("SELECT 1 FROM allocations WHERE student_id = ? AND status = 'Active'", (sid,)):
        raise ValidationError("You do not have a room to vacate.")
    if _rows("SELECT 1 FROM checkouts WHERE student_id = ? AND status = 'Requested'", (sid,)):
        raise ValidationError("You already have a checkout request open.")
    cur = _exec("INSERT INTO checkouts (student_id, vacate_on, reason) VALUES (?,?,?)", (sid, day.isoformat(), reason))
    log_audit("Checkout", "Request", str(cur.lastrowid), "Success", "Student asked to vacate the room.")
    return cur.lastrowid


def cancel_checkout() -> None:
    sid = _me()
    cur = _exec("UPDATE checkouts SET status = 'Cancelled', decided_at = datetime('now') WHERE student_id = ? AND status = 'Requested'", (sid,))
    if cur.rowcount == 0:
        raise ValidationError("You have no open checkout request.")


def my_checkout():
    sid = _me()
    rows = _rows("SELECT * FROM checkouts WHERE student_id = ? ORDER BY checkout_id DESC LIMIT 1", (sid,))
    if not rows:
        return None
    r = rows[0]
    r["owed"] = _owed(sid) if r["status"] == "Requested" else 0
    return r


def parent_view(student_id):
    """Latest checkout request of the student, for the parent summary (open or completed only)."""
    rows = _rows("SELECT vacate_on, status, dues_cleared_at FROM checkouts WHERE student_id = ? AND status IN ('Requested','Completed') "
                 "ORDER BY checkout_id DESC LIMIT 1", (student_id,))
    return rows[0] if rows else None


# ------------------------------------------------------------ accountant
def pending_dues() -> list:
    """Open requests waiting for the dues check, with what the student still owes."""
    session.require_roles(("Accountant",), "view checkout dues")
    rows = _rows("""SELECT c.checkout_id, c.student_id, s.name AS student_name, s.registration_number AS reg_no, c.vacate_on, c.dues_cleared_at
                    FROM checkouts c JOIN students s ON s.student_id = c.student_id WHERE c.status = 'Requested' ORDER BY c.checkout_id""")
    for r in rows:
        r["owed"] = _owed(r["student_id"])
    return rows


def clear_dues(checkout_id) -> None:
    session.require_roles(("Accountant",), "clear checkout dues")
    c = _open(checkout_id)
    owed = _owed(c["student_id"])
    if owed:
        raise ValidationError(f"The student still owes {rupees(owed)}. Dues can be cleared only when nothing is unpaid.")
    _exec("UPDATE checkouts SET dues_cleared_by = ?, dues_cleared_at = datetime('now') WHERE checkout_id = ?", (session.get_user(), c["checkout_id"]))
    log_audit("Checkout", "DuesCleared", str(c["checkout_id"]), "Success", "Dues cleared for checkout.")


# ------------------------------------------------------------ warden
def list_requests(open_only=True) -> list:
    session.require_roles(("Warden",), "view checkouts")
    rows = _rows("""SELECT c.*, s.name AS student_name, rm.room_number FROM checkouts c JOIN students s ON s.student_id = c.student_id
                    LEFT JOIN allocations a ON a.student_id = c.student_id AND a.status = 'Active'
                    LEFT JOIN rooms rm ON rm.room_id = a.room_id
                    WHERE (? = 0 OR c.status = 'Requested') ORDER BY c.checkout_id DESC""", (1 if open_only else 0,))
    return rows


def open_count() -> int:
    session.require_roles(("Warden",), "view checkouts")
    return _rows("SELECT COUNT(*) AS n FROM checkouts WHERE status = 'Requested' AND dues_cleared_at IS NOT NULL")[0]["n"]


def complete_checkout(checkout_id, note) -> None:
    """Room and keys checked: release the room. Needs the dues clearance first."""
    session.require_roles(("Warden",), "complete a checkout")
    c = _open(checkout_id)
    note = " ".join(str(note or "").split())
    if len(note) < 3:
        raise ValidationError("Write what you checked, for example 'Keys returned, room undamaged'.")
    if not c["dues_cleared_at"]:
        raise ValidationError("The Accountant has not cleared this student's dues yet.")
    owed = _owed(c["student_id"])
    if owed:
        raise ValidationError(f"New dues of {rupees(owed)} appeared after clearance. Ask the Accountant to look again.")
    alloc = _rows("SELECT allocation_id FROM allocations WHERE student_id = ? AND status = 'Active'", (c["student_id"],))
    if alloc:
        allocation_service.release_allocation(alloc[0]["allocation_id"])
    _exec("UPDATE checkouts SET status = 'Completed', room_note = ?, decided_by = ?, decided_at = datetime('now') WHERE checkout_id = ?",
          (note[:200], session.get_user(), c["checkout_id"]))
    log_audit("Checkout", "Complete", str(c["checkout_id"]), "Success", "Room released at checkout.")


def decline_checkout(checkout_id, reason) -> None:
    session.require_roles(("Warden",), "decline a checkout")
    c = _open(checkout_id)
    reason = " ".join(str(reason or "").split())
    if len(reason) < 3:
        raise ValidationError("Give a reason for declining.")
    _exec("UPDATE checkouts SET status = 'Declined', room_note = ?, decided_by = ?, decided_at = datetime('now') WHERE checkout_id = ?",
          (reason[:200], session.get_user(), c["checkout_id"]))
