"""Parent portal: read-only view of one linked student. The student always comes from the session, never from the caller."""
from datetime import date, datetime, timedelta

from app.database.db import get_connection
from app.services import checkout_service, renewal_service
from app.utils import session
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError


def _child() -> int:
    if session.get_role() != "Parent" or session.get_student_id() is None:
        raise ValidationError("This page is only available to parent accounts.")
    return session.get_student_id()


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def overview() -> dict:
    sid = _child()
    student = _rows("SELECT name, registration_number, contact_number, gender FROM students WHERE student_id = ?", (sid,))
    if not student:
        raise ValidationError("Your child's record was not found. Contact the hostel office.")
    room = _rows("""SELECT r.room_number, r.room_type, r.floor, r.hostel_type FROM allocations a JOIN rooms r ON r.room_id = a.room_id
                    WHERE a.student_id = ? AND a.status = 'Active'""", (sid,))
    start = (date.today() - timedelta(days=29)).isoformat()
    att = {"Present": 0, "Absent": 0}
    for r in _rows("SELECT status, COUNT(*) AS n FROM student_attendance WHERE student_id = ? AND att_date >= ? GROUP BY status", (sid, start)):
        att[r["status"]] = r["n"]
    marked = att["Present"] + att["Absent"]
    today = date.today().isoformat()
    tonight = _rows("SELECT status FROM student_attendance WHERE student_id = ? AND att_date = ?", (sid, today))
    on_leave = bool(_rows("SELECT 1 FROM leaves WHERE student_id = ? AND status = 'On Leave' AND from_date <= ? AND to_date >= ?", (sid, today, today)))
    gate = _rows("SELECT direction, logged_at, late FROM gate_log WHERE student_id = ? ORDER BY gate_id DESC LIMIT 1", (sid,))
    due = _rows("SELECT COALESCE(SUM(amount_paise), 0) AS t FROM fee_charges WHERE student_id = ? AND status = 'Unpaid'", (sid,))[0]["t"]
    fines = _rows("SELECT COALESCE(SUM(amount_paise), 0) AS t FROM fines WHERE student_id = ? AND status = 'Unpaid'", (sid,))[0]["t"]
    outing = _rows("SELECT destination, out_at, return_by, status FROM outings WHERE student_id = ? AND status IN ('Pending','Approved','Out') "
                   "ORDER BY outing_id DESC LIMIT 1", (sid,))
    guardian = _rows("SELECT name, relation, phone FROM guardians WHERE student_id = ?", (sid,))
    warden = _rows("SELECT username FROM users WHERE role = 'Warden' ORDER BY user_id LIMIT 1")
    return {"student": student[0], "room": room[0] if room else None,
            "attendance": {**att, "percent": round(att["Present"] * 100 / marked) if marked else None},
            "tonight": tonight[0]["status"] if tonight else ("Leave" if on_leave else "Not marked yet"),
            "on_leave": on_leave, "gate": localise_rows(gate, "logged_at")[0] if gate else None,
            "fees_due_paise": due, "fines_due_paise": fines, "outing": outing[0] if outing else None,
            "renewal": renewal_service.parent_view(sid) if room else None,
            "checkout": checkout_service.parent_view(sid),
            "guardian": guardian[0] if guardian else None, "warden": warden[0]["username"] if warden else None}


def fees() -> dict:
    sid = _child()
    charges = localise_rows(_rows("""SELECT head, amount_paise, due_date, status, paid_at, receipt_number,
                                            CASE WHEN status = 'Unpaid' AND due_date < date('now') THEN 1 ELSE 0 END AS overdue,
                                            CASE WHEN status = 'Unpaid' AND due_date BETWEEN date('now') AND date('now', '+7 days') THEN 1 ELSE 0 END AS due_soon
                                     FROM fee_charges WHERE student_id = ? ORDER BY due_date DESC, charge_id DESC""", (sid,)), "paid_at")
    fines = localise_rows(_rows("SELECT reason, amount_paise, status, paid_at, receipt_number FROM fines WHERE student_id = ? ORDER BY fine_id DESC",
                                (sid,)), "paid_at")
    deposit = _rows("SELECT amount_paise, received_on, status, refunded_on FROM deposits WHERE student_id = ? LIMIT 1", (sid,))
    return {"charges": charges, "fines": fines, "deposit": deposit[0] if deposit else None}


def activity() -> dict:
    sid = _child()
    start = (date.today() - timedelta(days=13)).isoformat()
    return {
        "leaves": _rows("SELECT from_date, to_date, reason, status, decision_note FROM leaves WHERE student_id = ? ORDER BY leave_id DESC LIMIT 20", (sid,)),
        "outings": _rows("SELECT destination, purpose, out_at, return_by, status, late FROM outings WHERE student_id = ? ORDER BY outing_id DESC LIMIT 20", (sid,)),
        "attendance": _rows("SELECT att_date, status FROM student_attendance WHERE student_id = ? AND att_date >= ? ORDER BY att_date DESC", (sid, start)),
        "gate": localise_rows(_rows("SELECT direction, logged_at, late FROM gate_log WHERE student_id = ? ORDER BY gate_id DESC LIMIT 15", (sid,)), "logged_at"),
        "complaints": _rows("SELECT category, description, status, created_at FROM complaints WHERE student_id = ? ORDER BY complaint_id DESC LIMIT 10", (sid,)),
        "health": _rows("SELECT visited_at, complaint, outcome FROM health_visits WHERE student_id = ? ORDER BY visit_id DESC LIMIT 10", (sid,)),
        "certificates": _rows("SELECT from_date, to_date, reason FROM medical_certificates WHERE student_id = ? ORDER BY cert_id DESC LIMIT 10", (sid,)),
        "discipline": _rows("SELECT created_at, category, severity, status, action_taken FROM discipline_cases WHERE student_id = ? ORDER BY case_id DESC LIMIT 10", (sid,)),
    }


def notices_and_events() -> dict:
    sid = _child()
    student = _rows("SELECT gender FROM students WHERE student_id = ?", (sid,))
    hostel = {"Male": "Boys", "Female": "Girls"}.get(student[0]["gender"] if student else "", "")
    notices = localise_rows(_rows("SELECT title, body, created_by, created_at FROM notices WHERE audience = 'All' OR audience = ? "
                                  "OR (audience = 'Student' AND student_id = ?) ORDER BY notice_id DESC LIMIT 30", (hostel, sid)), "created_at")
    events = _rows("SELECT event_date, title, kind FROM events WHERE event_date >= ? ORDER BY event_date, title LIMIT 30", (date.today().isoformat(),))
    parcels = _rows("SELECT sender, description, received_at FROM parcels WHERE student_id = ? AND collected_at IS NULL ORDER BY parcel_id DESC", (sid,))
    return {"notices": notices, "events": events, "parcels": localise_rows(parcels, "received_at")}
