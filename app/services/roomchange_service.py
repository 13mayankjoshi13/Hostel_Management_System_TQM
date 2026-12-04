"""Room change requests: a student asks, the Administrator decides and moves them."""
from app.database.db import get_connection
from app.services import allocation_service
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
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


def _admin(action):
    session.require_roles(("Administrator",), action)


def _my_id() -> int:
    session.require_roles(("Student",), "use room change requests")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def _active(student_id):
    rows = _rows("SELECT a.allocation_id, a.room_id, r.room_number FROM allocations a JOIN rooms r ON r.room_id = a.room_id "
                 "WHERE a.student_id = ? AND a.status = 'Active'", (student_id,))
    return rows[0] if rows else None


# ------------------------------------------------------------ student
def request_change(reason) -> int:
    sid = _my_id()
    reason = " ".join(str(reason or "").split())
    if len(reason) < 10:
        raise ValidationError("Explain why you want a different room (at least 10 characters).")
    current = _active(sid)
    if current is None:
        raise ValidationError("You do not have a room to change from.")
    if _rows("SELECT 1 FROM room_change_requests WHERE student_id = ? AND status = 'Pending'", (sid,)):
        raise ValidationError("You already have a request waiting for a decision.")
    cur = _exec("INSERT INTO room_change_requests (student_id, from_room_id, reason) VALUES (?,?,?)", (sid, current["room_id"], reason[:300]))
    log_audit("RoomChange", "Request", str(cur.lastrowid), "Success", "Room change requested.")
    return cur.lastrowid


def withdraw(request_id) -> None:
    sid = _my_id()
    request_id = validate_record_id(request_id, "Select a request first.")
    cur = _exec("UPDATE room_change_requests SET status = 'Withdrawn', decided_at = datetime('now') "
                "WHERE request_id = ? AND student_id = ? AND status = 'Pending'", (request_id, sid))
    if cur.rowcount != 1:
        raise ValidationError("Only your own pending request can be withdrawn.")


def my_requests() -> list:
    sid = _my_id()
    rows = _rows("""SELECT q.request_id, f.room_number AS from_room, t.room_number AS to_room, q.reason, q.status, q.note, q.created_at
                    FROM room_change_requests q JOIN rooms f ON f.room_id = q.from_room_id LEFT JOIN rooms t ON t.room_id = q.to_room_id
                    WHERE q.student_id = ? ORDER BY q.request_id DESC""", (sid,))
    return localise_rows(rows, "created_at")


# ------------------------------------------------------------ administrator
def list_requests(pending_only=True) -> list:
    _admin("view room change requests")
    rows = _rows("""SELECT q.request_id, s.name AS student_name, f.room_number AS from_room, t.room_number AS to_room,
                           q.reason, q.status, q.note, q.created_at
                    FROM room_change_requests q JOIN students s ON s.student_id = q.student_id JOIN rooms f ON f.room_id = q.from_room_id
                    LEFT JOIN rooms t ON t.room_id = q.to_room_id
                    WHERE (? = 0 OR q.status = 'Pending') ORDER BY q.request_id DESC""", (int(pending_only),))
    return localise_rows(rows, "created_at")


def vacant_rooms() -> list:
    _admin("view vacant rooms")
    return _rows("""SELECT r.room_id, r.room_number, r.room_type, r.capacity - COUNT(a.allocation_id) AS free
                    FROM rooms r LEFT JOIN allocations a ON a.room_id = r.room_id AND a.status = 'Active'
                    GROUP BY r.room_id HAVING free > 0 ORDER BY r.room_number""")


def approve(request_id, room_id) -> None:
    """Move the student: release the old bed, take the new one; put the old one back if the new room is refused."""
    _admin("approve room changes")
    request_id = validate_record_id(request_id, "Select a request first.")
    room_id = validate_record_id(room_id, "Pick the room to move the student to.")
    rows = _rows("SELECT * FROM room_change_requests WHERE request_id = ? AND status = 'Pending'", (request_id,))
    if not rows:
        raise ValidationError("Only a pending request can be approved.")
    req = rows[0]
    current = _active(req["student_id"])
    if current is None:
        raise ValidationError("This student no longer has a room.")
    if current["room_id"] == room_id:
        raise ValidationError("The student is already in that room.")
    allocation_service.release_allocation(current["allocation_id"])
    try:
        allocation_service.allocate_room(req["student_id"], room_id)
    except ValidationError:
        allocation_service.allocate_room(req["student_id"], current["room_id"])
        raise
    _exec("UPDATE room_change_requests SET status = 'Approved', to_room_id = ?, decided_by = ?, decided_at = datetime('now') WHERE request_id = ?",
          (room_id, session.get_user(), request_id))
    log_audit("RoomChange", "Approve", str(request_id), "Success", "Room change approved and student moved.")


def reject(request_id, note) -> None:
    _admin("reject room changes")
    request_id = validate_record_id(request_id, "Select a request first.")
    note = " ".join(str(note or "").split())
    if len(note) < 3:
        raise ValidationError("Give a reason for rejecting the request.")
    cur = _exec("UPDATE room_change_requests SET status = 'Rejected', note = ?, decided_by = ?, decided_at = datetime('now') "
                "WHERE request_id = ? AND status = 'Pending'", (note[:200], session.get_user(), request_id))
    if cur.rowcount != 1:
        raise ValidationError("Only a pending request can be rejected.")
    log_audit("RoomChange", "Reject", str(request_id), "Success", "Room change rejected.")


def pending_count() -> int:
    _admin("view room change totals")
    return _rows("SELECT COUNT(*) AS n FROM room_change_requests WHERE status = 'Pending'")[0]["n"]
