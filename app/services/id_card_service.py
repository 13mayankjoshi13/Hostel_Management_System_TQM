"""Digital student ID: a unique QR token per student, shown to the student and checked at hostel facilities."""
import secrets

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

PREFIX = "TQM-"


def _build(conn, student_id, create=True) -> dict:
    s = conn.execute("SELECT student_id, name, registration_number, gender FROM students WHERE student_id = ?", (student_id,)).fetchone()
    if s is None:
        raise ValidationError("No student found.")
    row = conn.execute("SELECT token, issued_at, revoked FROM student_id_cards WHERE student_id = ?", (student_id,)).fetchone()
    if row is None and create:
        conn.execute("INSERT INTO student_id_cards (student_id, token) VALUES (?, ?)", (student_id, PREFIX + secrets.token_urlsafe(12)))
        conn.commit()
        row = conn.execute("SELECT token, issued_at, revoked FROM student_id_cards WHERE student_id = ?", (student_id,)).fetchone()
    room = conn.execute("SELECT r.room_number, r.floor, r.hostel_type FROM allocations a JOIN rooms r ON r.room_id = a.room_id "
                        "WHERE a.student_id = ? AND a.status = 'Active'", (student_id,)).fetchone()
    on_leave = conn.execute("SELECT 1 FROM leaves WHERE student_id = ? AND status = 'On Leave' AND from_date <= date('now','localtime') "
                            "AND to_date >= date('now','localtime')", (student_id,)).fetchone()
    out = conn.execute("SELECT 1 FROM outings WHERE student_id = ? AND left_at IS NOT NULL AND returned_at IS NULL", (student_id,)).fetchone()
    revoked = bool(row["revoked"]) if row else False
    status = ("Revoked" if revoked else "No room" if not room else "On leave" if on_leave else "Out on pass" if out else "In hostel")
    floor = None if not room else ("Ground floor" if room["floor"] == 0 else f"Floor {room['floor']}")
    return {"student_id": s["student_id"], "name": s["name"], "registration_number": s["registration_number"],
            "room_number": room["room_number"] if room else None,
            "block": (f"{room['hostel_type'] or 'Unassigned'} hostel · {floor}") if room else None,
            "status": status, "valid": status in ("In hostel", "On leave", "Out on pass"),
            "token": row["token"] if row else None, "issued_at": row["issued_at"] if row else None}


def _card(student_id, create=True) -> dict:
    conn = get_connection()
    try:
        return _build(conn, student_id, create)
    finally:
        conn.close()


def my_card() -> dict:
    session.require_roles(("Student",), "show your ID card")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return _card(sid)


def card_for(student_id) -> dict:
    session.require_roles(session.WARDEN_ROLES, "open a student ID card")
    return _card(validate_record_id(student_id, "Select a student first."))


def reissue(student_id) -> dict:
    """New QR for a lost or leaked card; the old code stops working."""
    session.require_roles(session.WARDEN_ROLES, "reissue an ID card")
    sid = validate_record_id(student_id, "Select a student first.")
    _card(sid)
    conn = get_connection()
    try:
        conn.execute("UPDATE student_id_cards SET token = ?, issued_at = datetime('now'), revoked = 0 WHERE student_id = ?",
                     (PREFIX + secrets.token_urlsafe(12), sid))
        conn.commit()
    finally:
        conn.close()
    log_audit("IDCard", "Reissue", str(sid), "Success", "ID card QR reissued.")
    return _card(sid)


def verify(code) -> dict:
    """Security checks a scanned QR text (or a typed registration number) and sees who the student is."""
    session.require_roles(("Security Staff",), "verify student IDs")
    code = " ".join(str(code or "").split())
    if len(code) < 4:
        raise ValidationError("Scan the QR or type the registration number.")
    conn = get_connection()
    try:
        row = conn.execute("SELECT student_id FROM student_id_cards WHERE token = ?", (code,)).fetchone()
        sid = row["student_id"] if row else None
        if sid is None:
            hit = conn.execute("SELECT student_id FROM students WHERE registration_number = ? COLLATE NOCASE", (code,)).fetchone()
            sid = hit["student_id"] if hit else None
        if sid is None:
            log_audit("IDCard", "Verify", code[:20], "Failure", "Unknown ID.")
            raise ValidationError("Not a valid hostel ID.")
        card = _build(conn, sid)
        card["by_qr"] = row is not None
    finally:
        conn.close()
    log_audit("IDCard", "Verify", str(sid), "Success" if card["valid"] else "Failure", f"ID check: {card['status']}.")
    return card
