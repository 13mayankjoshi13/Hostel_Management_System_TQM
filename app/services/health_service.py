"""Medical Officer's own work: sick-room visits, medicine stock and medical certificates."""
import sqlite3
from datetime import date, timedelta

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

OUTCOMES = ("Treated, sent back", "Resting in sick room", "Referred to hospital")
RESTING = "Resting in sick room"
EXPIRY_WARNING_DAYS = 30
MAX_CERT_DAYS = 30


def _guard(action):
    session.require_roles(session.MEDICAL_ROLES, action)


def _text(value, label, minimum=3, maximum=300):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    return value[:maximum]


def _day(value, label) -> str:
    try:
        return date.fromisoformat(str(value or "").strip()).isoformat()
    except ValueError:
        raise ValidationError(f"{label} must be a date like 2026-12-31.")


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _student(student_id) -> int:
    student_id = validate_record_id(student_id, "Select a student first.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    return student_id


def student_options() -> list:
    _guard("view the student list")
    return _rows("SELECT student_id, name, registration_number FROM students ORDER BY name")


# ------------------------------------------------------------ visits
def open_visit(student_id, complaint, diagnosis, treatment, outcome) -> int:
    _guard("record sick-room visits")
    student_id = _student(student_id)
    if outcome not in OUTCOMES:
        raise ValidationError("Pick what happened after the visit.")
    complaint, diagnosis, treatment = _text(complaint, "Complaint"), _text(diagnosis, "Diagnosis"), _text(treatment, "Treatment")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO health_visits (student_id, complaint, diagnosis, treatment, outcome, seen_by, discharged_at) "
                           "VALUES (?,?,?,?,?,?, CASE WHEN ? = ? THEN NULL ELSE datetime('now') END)",
                           (student_id, complaint, diagnosis, treatment, outcome, session.get_user(), outcome, RESTING))
        conn.commit()
    finally:
        conn.close()
    log_audit("Health", "Visit", str(cur.lastrowid), "Success", f"Sick-room visit recorded: {outcome}.")
    return cur.lastrowid


def discharge(visit_id) -> None:
    _guard("discharge from the sick room")
    visit_id = validate_record_id(visit_id, "Select a visit first.")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE health_visits SET outcome = 'Treated, sent back', discharged_at = datetime('now') "
                           "WHERE visit_id = ? AND outcome = ?", (visit_id, RESTING))
        conn.commit()
        if cur.rowcount != 1:
            raise ValidationError("Only a student resting in the sick room can be discharged.")
    finally:
        conn.close()
    log_audit("Health", "Discharge", str(visit_id), "Success", "Discharged from the sick room.")


def list_visits(resting_only: bool = False, limit: int = 200) -> list:
    _guard("view sick-room visits")
    rows = _rows("""SELECT v.visit_id, s.name AS student_name, v.complaint, v.diagnosis, v.treatment, v.outcome, v.visited_at,
                           (SELECT COUNT(*) FROM health_visits x WHERE x.student_id = v.student_id
                              AND x.visited_at >= datetime('now', '-30 days')) AS visits_30d
                    FROM health_visits v JOIN students s ON s.student_id = v.student_id
                    WHERE (? = 0 OR v.outcome = ?) ORDER BY v.visit_id DESC LIMIT ?""", (int(resting_only), RESTING, int(limit)))
    return localise_rows(rows, "visited_at")


# ------------------------------------------------------------ medicines
def add_medicine(name, unit, quantity, reorder_level, expiry_date) -> int:
    _guard("add medicines")
    name, unit = _text(name, "Medicine name", 2, 60), _text(unit, "Unit", 2, 20)
    try:
        quantity, reorder_level = int(quantity), int(reorder_level)
    except (TypeError, ValueError):
        raise ValidationError("Quantity and reorder level must be whole numbers.")
    if quantity < 0 or reorder_level < 0 or quantity > 100000:
        raise ValidationError("Quantity and reorder level must be between 0 and 100000.")
    expiry = _day(expiry_date, "Expiry date")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO medicine_stock (name, unit, quantity, reorder_level, expiry_date) VALUES (?,?,?,?,?)",
                           (name, unit, quantity, reorder_level, expiry))
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValidationError("That medicine is already in the list. Restock it instead.")
    finally:
        conn.close()
    log_audit("Medicine", "Add", str(cur.lastrowid), "Success", f"{name} added ({quantity} {unit}).")
    return cur.lastrowid


def restock(medicine_id, quantity, new_expiry=None) -> None:
    _guard("restock medicines")
    medicine_id = validate_record_id(medicine_id, "Select a medicine first.")
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError("Quantity must be a whole number.")
    if not 1 <= quantity <= 100000:
        raise ValidationError("Quantity must be between 1 and 100000.")
    expiry = _day(new_expiry, "Expiry date") if new_expiry else None
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE medicine_stock SET quantity = quantity + ?, expiry_date = COALESCE(?, expiry_date) WHERE medicine_id = ?",
                           (quantity, expiry, medicine_id))
        conn.commit()
        if cur.rowcount != 1:
            raise ValidationError("That medicine does not exist.")
    finally:
        conn.close()
    log_audit("Medicine", "Restock", str(medicine_id), "Success", f"Added {quantity}.")


def list_medicines() -> list:
    _guard("view medicine stock")
    rows = _rows("SELECT * FROM medicine_stock ORDER BY name")
    today = date.today()
    for r in rows:
        exp = date.fromisoformat(r["expiry_date"])
        r["expired"] = exp < today
        r["expiring"] = not r["expired"] and exp <= today + timedelta(days=EXPIRY_WARNING_DAYS)
        r["low"] = r["quantity"] <= r["reorder_level"]
        r["note"] = "Expired" if r["expired"] else "Expiring soon" if r["expiring"] else "Low stock" if r["low"] else ""
    return rows


def issue_medicine(visit_id, medicine_id, quantity) -> None:
    _guard("issue medicines")
    visit_id = validate_record_id(visit_id, "Select a visit first.")
    medicine_id = validate_record_id(medicine_id, "Select a medicine first.")
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError("Quantity must be a whole number.")
    if not 1 <= quantity <= 1000:
        raise ValidationError("Quantity must be between 1 and 1000.")
    conn = get_connection()
    try:
        if conn.execute("SELECT 1 FROM health_visits WHERE visit_id = ?", (visit_id,)).fetchone() is None:
            raise ValidationError("That visit does not exist.")
        med = conn.execute("SELECT name, quantity, expiry_date FROM medicine_stock WHERE medicine_id = ?", (medicine_id,)).fetchone()
        if med is None:
            raise ValidationError("That medicine does not exist.")
        if date.fromisoformat(med["expiry_date"]) < date.today():
            raise ValidationError(f"{med['name']} has expired and cannot be issued.")
        cur = conn.execute("UPDATE medicine_stock SET quantity = quantity - ? WHERE medicine_id = ? AND quantity >= ?",
                           (quantity, medicine_id, quantity))
        if cur.rowcount != 1:
            raise ValidationError(f"Only {med['quantity']} of {med['name']} left.")
        conn.execute("INSERT INTO medicine_issues (visit_id, medicine_id, quantity) VALUES (?,?,?)", (visit_id, medicine_id, quantity))
        conn.commit()
    finally:
        conn.close()
    log_audit("Medicine", "Issue", str(visit_id), "Success", f"Issued {quantity} x {med['name']}.")


def visit_medicines(visit_id) -> list:
    _guard("view issued medicines")
    return _rows("""SELECT m.name, i.quantity, m.unit FROM medicine_issues i JOIN medicine_stock m ON m.medicine_id = i.medicine_id
                    WHERE i.visit_id = ? ORDER BY i.issue_id""", (validate_record_id(visit_id, "Select a visit first."),))


# ------------------------------------------------------------ certificates
def issue_certificate(student_id, from_date, to_date, reason) -> int:
    _guard("issue medical certificates")
    student_id = _student(student_id)
    start, end = _day(from_date, "From date"), _day(to_date, "To date")
    if end < start:
        raise ValidationError("The end date cannot be before the start date.")
    if (date.fromisoformat(end) - date.fromisoformat(start)).days + 1 > MAX_CERT_DAYS:
        raise ValidationError(f"A certificate can cover at most {MAX_CERT_DAYS} days.")
    if start < (date.today() - timedelta(days=7)).isoformat():
        raise ValidationError("A certificate cannot start more than 7 days in the past.")
    reason = _text(reason, "Reason", 5)
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO medical_certificates (student_id, from_date, to_date, reason, issued_by) VALUES (?,?,?,?,?)",
                           (student_id, start, end, reason, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Health", "Certificate", str(cur.lastrowid), "Success", f"Medical certificate {start} to {end}.")
    return cur.lastrowid


def list_certificates(limit: int = 200) -> list:
    _guard("view medical certificates")
    rows = _rows("""SELECT c.cert_id, s.name AS student_name, c.from_date, c.to_date, c.reason, c.issued_at
                    FROM medical_certificates c JOIN students s ON s.student_id = c.student_id
                    ORDER BY c.cert_id DESC LIMIT ?""", (int(limit),))
    return localise_rows(rows, "issued_at")


# ------------------------------------------------------------ summary
def summary() -> dict:
    _guard("view the health summary")
    visits = list_visits(limit=1000)
    today = date.today().isoformat()
    meds = list_medicines()
    month = today[:7]
    return {"resting": sum(1 for v in visits if v["outcome"] == RESTING),
            "visits_today": sum(1 for v in visits if v["visited_at"][:10] == today),
            "low_stock": sum(1 for m in meds if m["low"] and not m["expired"]),
            "expiry_issues": sum(1 for m in meds if m["expired"] or m["expiring"]),
            "certificates_month": sum(1 for c in list_certificates(1000) if c["issued_at"][:7] == month)}
