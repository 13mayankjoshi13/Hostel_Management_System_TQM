"""Staff front desk: parcels, document and NOC requests, visitor pre-approval. Students get a read view and can raise requests."""
from datetime import date, timedelta

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

KINDS = ("Bonafide certificate", "No Objection Certificate (NOC)", "Hostel leaving certificate", "ID card replacement", "Room allotment letter")
STATUSES = ("Pending", "Ready", "Issued", "Rejected")
RELATIONS = ("Parent", "Sibling", "Relative", "Guardian", "Friend", "Other")
MAX_AHEAD_DAYS = 30


def _desk(action):
    session.require_roles(("Staff",), action)


def _text(value, label, minimum=3, maximum=200):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    return value[:maximum]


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


def _student(student_id) -> int:
    student_id = validate_record_id(student_id, "Select a student first.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    return student_id


def _my_id() -> int:
    session.require_roles(("Student",), "view your front-desk items")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def student_options() -> list:
    _desk("view the student list")
    return _rows("SELECT student_id, name, registration_number FROM students ORDER BY name")


# ------------------------------------------------------------ parcels
def log_parcel(student_id, sender, description) -> int:
    _desk("log parcels")
    student_id = _student(student_id)
    cur = _exec("INSERT INTO parcels (student_id, sender, description, received_by) VALUES (?,?,?,?)",
                (student_id, _text(sender, "Sender"), _text(description, "Description"), session.get_user()))
    log_audit("FrontDesk", "Parcel", str(cur.lastrowid), "Success", "Parcel logged.")
    return cur.lastrowid


def collect_parcel(parcel_id) -> None:
    _desk("hand over parcels")
    parcel_id = validate_record_id(parcel_id, "Select a parcel first.")
    cur = _exec("UPDATE parcels SET collected_at = datetime('now') WHERE parcel_id = ? AND collected_at IS NULL", (parcel_id,))
    if cur.rowcount != 1:
        raise ValidationError("That parcel was already handed over.")
    log_audit("FrontDesk", "ParcelCollected", str(parcel_id), "Success", "Parcel handed over.")


def list_parcels(waiting_only=False, limit=200) -> list:
    _desk("view parcels")
    rows = _rows("""SELECT p.parcel_id, s.name AS student_name, p.sender, p.description, p.received_at, p.collected_at,
                           CAST(julianday('now') - julianday(p.received_at) AS INTEGER) AS days_waiting
                    FROM parcels p JOIN students s ON s.student_id = p.student_id
                    WHERE (? = 0 OR p.collected_at IS NULL) ORDER BY p.parcel_id DESC LIMIT ?""", (int(waiting_only), int(limit)))
    return localise_rows(rows, "received_at", "collected_at")


# ------------------------------------------------------------ document requests
def _check_kind(kind):
    if kind not in KINDS:
        raise ValidationError("Pick a document type.")


def _open_duplicate(student_id, kind) -> bool:
    return bool(_rows("SELECT 1 FROM desk_requests WHERE student_id = ? AND kind = ? AND status IN ('Pending','Ready')", (student_id, kind)))


def raise_request(kind, purpose, student_id=None) -> int:
    """Staff raise one for a walk-in student; a student raises one for themselves."""
    if session.get_role() == "Staff":
        student_id, source = _student(student_id), "Desk"
    else:
        student_id, source = _my_id(), "Student"
    _check_kind(kind)
    purpose = _text(purpose, "Purpose")
    if _open_duplicate(student_id, kind):
        raise ValidationError("There is already an open request for this document.")
    cur = _exec("INSERT INTO desk_requests (student_id, kind, purpose, source) VALUES (?,?,?,?)", (student_id, kind, purpose, source))
    log_audit("FrontDesk", "Request", str(cur.lastrowid), "Success", f"{kind} requested.")
    return cur.lastrowid


def update_request(request_id, status, note="") -> None:
    _desk("handle document requests")
    request_id = validate_record_id(request_id, "Select a request first.")
    if status not in STATUSES[1:]:
        raise ValidationError("Pick Ready, Issued or Rejected.")
    note = " ".join(str(note or "").split())[:200]
    if status == "Rejected" and len(note) < 3:
        raise ValidationError("Give a reason when rejecting a request.")
    allowed = {"Ready": ("Pending",), "Issued": ("Pending", "Ready"), "Rejected": ("Pending", "Ready")}[status]
    cur = _exec(f"UPDATE desk_requests SET status = ?, note = ?, handled_by = ?, handled_at = datetime('now') "
                f"WHERE request_id = ? AND status IN ({','.join('?' * len(allowed))})",
                (status, note or None, session.get_user(), request_id, *allowed))
    if cur.rowcount != 1:
        raise ValidationError(f"This request cannot be moved to {status}.")
    log_audit("FrontDesk", "RequestUpdate", str(request_id), "Success", f"Request marked {status}.")


def list_requests(open_only=False, limit=200) -> list:
    _desk("view document requests")
    rows = _rows("""SELECT r.request_id, s.name AS student_name, r.kind, r.purpose, r.status, r.note, r.source, r.created_at
                    FROM desk_requests r JOIN students s ON s.student_id = r.student_id
                    WHERE (? = 0 OR r.status IN ('Pending','Ready')) ORDER BY r.request_id DESC LIMIT ?""", (int(open_only), int(limit)))
    return localise_rows(rows, "created_at")


# ------------------------------------------------------------ visitor pre-approval
def pre_approve(student_id, visitor_name, relation, visit_date, purpose) -> int:
    _desk("pre-approve visitors")
    student_id = _student(student_id)
    if relation not in RELATIONS:
        raise ValidationError("Pick the visitor's relation.")
    try:
        day = date.fromisoformat(str(visit_date or "").strip())
    except ValueError:
        raise ValidationError("Visit date must be a date like 2026-12-31.")
    if day < date.today() or day > date.today() + timedelta(days=MAX_AHEAD_DAYS):
        raise ValidationError(f"Visit date must be within the next {MAX_AHEAD_DAYS} days.")
    cur = _exec("INSERT INTO visitor_preapprovals (student_id, visitor_name, relation, visit_date, purpose, created_by) VALUES (?,?,?,?,?,?)",
                (student_id, _text(visitor_name, "Visitor name", 2, 80), relation, day.isoformat(), _text(purpose, "Purpose"), session.get_user()))
    log_audit("FrontDesk", "PreApproval", str(cur.lastrowid), "Success", "Visitor pre-approved.")
    return cur.lastrowid


def cancel_preapproval(approval_id) -> None:
    _desk("cancel visitor approvals")
    approval_id = validate_record_id(approval_id, "Select an approval first.")
    cur = _exec("UPDATE visitor_preapprovals SET status = 'Cancelled' WHERE approval_id = ? AND status = 'Expected' AND visit_date >= date('now')",
                (approval_id,))
    if cur.rowcount != 1:
        raise ValidationError("Only an upcoming approval can be cancelled.")
    log_audit("FrontDesk", "PreApprovalCancel", str(approval_id), "Success", "Visitor approval cancelled.")


def list_preapprovals(upcoming_only=True, limit=200) -> list:
    _desk("view visitor approvals")
    return _rows("""SELECT a.approval_id, s.name AS student_name, a.visitor_name, a.relation, a.visit_date, a.purpose, a.status
                    FROM visitor_preapprovals a JOIN students s ON s.student_id = a.student_id
                    WHERE (? = 0 OR (a.status = 'Expected' AND a.visit_date >= date('now'))) ORDER BY a.visit_date, a.approval_id LIMIT ?""",
                 (int(upcoming_only), int(limit)))


def recent_outcomes(days=7) -> list:
    """Past approvals with what happened: Arrived, No-show or Cancelled."""
    _desk("view past visitor approvals")
    return _rows("""SELECT a.approval_id, s.name AS student_name, a.visitor_name, a.relation, a.visit_date, a.purpose,
                           CASE WHEN a.status = 'Cancelled' THEN 'Cancelled' WHEN a.visitor_id IS NOT NULL THEN 'Arrived' ELSE 'No-show' END AS outcome
                    FROM visitor_preapprovals a JOIN students s ON s.student_id = a.student_id
                    WHERE a.visit_date < date('now','localtime') AND a.visit_date >= date('now','localtime', ?)
                    ORDER BY a.visit_date DESC, a.approval_id DESC""", (f"-{int(days)} days",))


# ------------------------------------------------------------ student view
def my_desk() -> dict:
    sid = _my_id()
    parcels = localise_rows(_rows("SELECT parcel_id, sender, description, received_at, collected_at FROM parcels WHERE student_id = ? "
                                  "ORDER BY parcel_id DESC", (sid,)), "received_at", "collected_at")
    requests = localise_rows(_rows("SELECT request_id, kind, purpose, status, note, created_at FROM desk_requests WHERE student_id = ? "
                                   "ORDER BY request_id DESC", (sid,)), "created_at")
    visitors = _rows("SELECT visitor_name, relation, visit_date, purpose FROM visitor_preapprovals WHERE student_id = ? AND status = 'Expected' "
                     "AND visit_date >= date('now') ORDER BY visit_date", (sid,))
    return {"parcels": parcels, "requests": requests, "visitors": visitors}


# ------------------------------------------------------------ summary
def summary() -> dict:
    _desk("view the front-desk summary")
    return {"parcels_waiting": _rows("SELECT COUNT(*) AS n FROM parcels WHERE collected_at IS NULL")[0]["n"],
            "requests_open": _rows("SELECT COUNT(*) AS n FROM desk_requests WHERE status IN ('Pending','Ready')")[0]["n"],
            "requests_pending": _rows("SELECT COUNT(*) AS n FROM desk_requests WHERE status = 'Pending'")[0]["n"],
            "visitors_today": _rows("SELECT COUNT(*) AS n FROM visitor_preapprovals WHERE status = 'Expected' AND visit_date = date('now')")[0]["n"],
            "visitors_upcoming": _rows("SELECT COUNT(*) AS n FROM visitor_preapprovals WHERE status = 'Expected' AND visit_date >= date('now')")[0]["n"]}
