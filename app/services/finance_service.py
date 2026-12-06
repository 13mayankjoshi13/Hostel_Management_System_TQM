"""Accountant's own work: fee charges, payments and receipts, dues follow-up, security deposits."""
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

FEE_HEADS = ("Hostel rent", "Mess fee", "Electricity", "Maintenance fund", "Other")
METHODS = ("Cash", "UPI", "Bank transfer", "Card")
MAX_RUPEES = 200000


def _guard(action):
    session.require_roles(session.FINANCE_ROLES, action)


def _paise(amount, label="amount") -> int:
    text = str(amount if amount is not None else "").strip().replace(",", "")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValidationError(f"Enter the {label} in rupees, for example 4500.")
    if not value.is_finite() or value != value.quantize(Decimal("0.01")):
        raise ValidationError(f"The {label} can have at most two decimal places.")
    if value < 1 or value > MAX_RUPEES:
        raise ValidationError(f"The {label} must be between 1 and {MAX_RUPEES:,} rupees.")
    return int(value * 100)


def _day(value, label) -> str:
    try:
        return date.fromisoformat(str(value or "").strip()).isoformat()
    except ValueError:
        raise ValidationError(f"{label} must be a date like 2026-12-31.")


def rupees(paise) -> str:
    return f"Rs {(paise or 0) / 100:,.2f}"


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


# ------------------------------------------------------------ charges
def raise_charge(student_id, head, amount, due_date) -> int:
    _guard("raise fee charges")
    student_id = _student(student_id)
    if head not in FEE_HEADS:
        raise ValidationError("Pick a fee head.")
    paise, due = _paise(amount), _day(due_date, "Due date")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO fee_charges (student_id, head, amount_paise, due_date, created_by) VALUES (?,?,?,?,?)",
                           (student_id, head, paise, due, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Fees", "Charge", str(cur.lastrowid), "Success", f"{head} {rupees(paise)} raised.")
    return cur.lastrowid


def raise_for_hostellers(head, amount, due_date) -> int:
    """Raise the same charge for every student with an active room. Students who already have it are skipped."""
    _guard("raise fee charges")
    if head not in FEE_HEADS:
        raise ValidationError("Pick a fee head.")
    paise, due = _paise(amount), _day(due_date, "Due date")
    conn = get_connection()
    try:
        ids = [r["student_id"] for r in conn.execute(
            "SELECT DISTINCT student_id FROM allocations WHERE status = 'Active' AND student_id NOT IN "
            "(SELECT student_id FROM fee_charges WHERE head = ? AND due_date = ?)", (head, due))]
        if not ids:
            raise ValidationError("Every student with a room already has this charge.")
        conn.executemany("INSERT INTO fee_charges (student_id, head, amount_paise, due_date, created_by) VALUES (?,?,?,?,?)",
                         [(i, head, paise, due, session.get_user()) for i in ids])
        conn.commit()
    finally:
        conn.close()
    log_audit("Fees", "BulkCharge", head, "Success", f"{head} {rupees(paise)} raised for {len(ids)} students.")
    return len(ids)


def _next_receipt(charge_id) -> str:
    return f"FEE-{datetime.now().year}-{charge_id:06d}"


def record_payment(charge_id, method, reference="") -> str:
    _guard("record fee payments")
    charge_id = validate_record_id(charge_id, "Select a charge first.")
    if method not in METHODS:
        raise ValidationError("Pick how the money was paid.")
    reference = " ".join(str(reference or "").split())
    if method != "Cash" and len(reference) < 4:
        raise ValidationError("Enter the transaction reference (at least 4 characters).")
    receipt = _next_receipt(charge_id)
    conn = get_connection()
    try:
        row = conn.execute("SELECT status, head, amount_paise FROM fee_charges WHERE charge_id = ?", (charge_id,)).fetchone()
        if row is None:
            raise ValidationError("That charge does not exist.")
        if row["status"] != "Unpaid":
            raise ValidationError(f"This charge is already {row['status'].lower()}.")
        conn.execute("UPDATE fee_charges SET status='Paid', paid_at=datetime('now'), method=?, reference=?, receipt_number=? "
                     "WHERE charge_id=? AND status='Unpaid'", (method, reference or None, receipt, charge_id))
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValidationError("That transaction reference was already used.")
    finally:
        conn.close()
    log_audit("Fees", "Pay", str(charge_id), "Success", f"{row['head']} {rupees(row['amount_paise'])} received by {method}.")
    return receipt


def waive_charge(charge_id) -> None:
    _guard("waive fee charges")
    charge_id = validate_record_id(charge_id, "Select a charge first.")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE fee_charges SET status='Waived' WHERE charge_id=? AND status='Unpaid'", (charge_id,))
        conn.commit()
        if cur.rowcount != 1:
            raise ValidationError("Only an unpaid charge can be waived.")
    finally:
        conn.close()
    log_audit("Fees", "Waive", str(charge_id), "Success", "Charge waived.")


def list_charges(status=None) -> list:
    _guard("view fee charges")
    rows = _rows("""SELECT c.charge_id, s.name AS student_name, c.head, c.amount_paise, c.due_date, c.status,
                           c.method, c.receipt_number, c.paid_at
                    FROM fee_charges c JOIN students s ON s.student_id = c.student_id
                    WHERE (? IS NULL OR c.status = ?) ORDER BY c.charge_id DESC""", (status, status))
    today = date.today().isoformat()
    for r in rows:
        r["amount"] = rupees(r["amount_paise"])
        r["overdue"] = r["status"] == "Unpaid" and r["due_date"] < today
    return localise_rows(rows, "paid_at")


# ------------------------------------------------------------ dues
def dues() -> list:
    """One row per student with anything unpaid (fines and fee charges)."""
    _guard("view dues")
    today = date.today()
    items = _rows("""SELECT student_id, amount_paise, due_date, 'fee' AS kind FROM fee_charges WHERE status = 'Unpaid'
                     UNION ALL SELECT student_id, amount_paise, date(created_at) AS due_date, 'fine' AS kind
                     FROM fines WHERE status = 'Unpaid'""")
    by = {}
    for it in items:
        d = by.setdefault(it["student_id"], {"fees": 0, "fines": 0, "oldest": it["due_date"]})
        d["fees" if it["kind"] == "fee" else "fines"] += it["amount_paise"]
        d["oldest"] = min(d["oldest"], it["due_date"])
    names = {r["student_id"]: r for r in _rows("SELECT student_id, name, registration_number FROM students")}
    follow = {r["student_id"]: r for r in _rows(
        "SELECT student_id, COUNT(*) AS n, MAX(created_at) AS last FROM dues_followups GROUP BY student_id")}
    reminded = {r["student_id"]: r["last"] for r in _rows(
        "SELECT student_id, MAX(created_at) AS last FROM dues_followups WHERE note LIKE ? GROUP BY student_id", (REMINDER_PREFIX + "%",))}
    out = []
    for sid, d in by.items():
        overdue = max(0, (today - date.fromisoformat(d["oldest"])).days)
        out.append({"student_id": sid, "student_name": names[sid]["name"], "reg_no": names[sid]["registration_number"],
                    "fees_due": d["fees"], "fines_due": d["fines"], "total_due": d["fees"] + d["fines"],
                    "oldest": d["oldest"], "days_overdue": overdue,
                    "followups": follow.get(sid, {"n": 0})["n"], "last_reminder": localise_rows(
                        [{"t": reminded[sid]}], "t")[0]["t"][:10] if sid in reminded else None})
    return sorted(out, key=lambda r: (-r["days_overdue"], -r["total_due"]))


REMINDER_PREFIX = "Reminder sent"


def _reminded_today(student_id) -> bool:
    return bool(_rows("SELECT 1 FROM dues_followups WHERE student_id = ? AND note LIKE ? AND date(created_at, 'localtime') = date('now', 'localtime')",
                      (student_id, REMINDER_PREFIX + "%")))


def send_reminder(student_id) -> int:
    """Put a fee reminder in the student's notices (parents see it too) and log it as a follow-up. Returns the amount due in paise."""
    _guard("send fee reminders")
    student_id = _student(student_id)
    row = [d for d in dues() if d["student_id"] == student_id]
    if not row:
        raise ValidationError("This student has nothing unpaid.")
    d = row[0]
    if _reminded_today(student_id):
        raise ValidationError("A reminder was already sent to this student today.")
    body = (f"You have {rupees(d['total_due'])} unpaid ({rupees(d['fees_due'])} fees, {rupees(d['fines_due'])} fines). "
            f"The oldest item was due on {d['oldest']}. Please pay at the accounts desk"
            f"{', or pay fines online from My Fines' if d['fines_due'] else ''}. Ignore this if you have already paid.")
    conn = get_connection()
    try:
        conn.execute("INSERT INTO notices (title, body, audience, student_id, created_by) VALUES ('Fee payment reminder', ?, 'Student', ?, ?)",
                     (body, student_id, session.get_user()))
        conn.execute("INSERT INTO dues_followups (student_id, note, followed_by) VALUES (?,?,?)",
                     (student_id, f"{REMINDER_PREFIX} through notice ({rupees(d['total_due'])} due)", session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Fees", "Reminder", str(student_id), "Success", "Fee reminder sent.")
    return d["total_due"]


def send_reminders_overdue() -> dict:
    """Remind every student with something past its due date who has not been reminded today."""
    _guard("send fee reminders")
    sent = skipped = 0
    for d in dues():
        if d["days_overdue"] < 1:
            continue
        if _reminded_today(d["student_id"]):
            skipped += 1
            continue
        send_reminder(d["student_id"])
        sent += 1
    return {"sent": sent, "already_reminded": skipped}


def log_followup(student_id, note) -> None:
    _guard("log dues follow-ups")
    student_id = _student(student_id)
    note = " ".join(str(note or "").split())
    if len(note) < 5:
        raise ValidationError("Write what was done (at least 5 characters), for example 'Called parent, will pay Friday'.")
    conn = get_connection()
    try:
        conn.execute("INSERT INTO dues_followups (student_id, note, followed_by) VALUES (?,?,?)", (student_id, note[:300], session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Fees", "Followup", str(student_id), "Success", "Dues follow-up logged.")


def followups(student_id) -> list:
    _guard("view dues follow-ups")
    return localise_rows(_rows("SELECT note, followed_by, created_at FROM dues_followups WHERE student_id = ? ORDER BY followup_id DESC",
                               (validate_record_id(student_id, "Select a student first."),)), "created_at")


# ------------------------------------------------------------ deposits
def receive_deposit(student_id, amount, received_on) -> None:
    _guard("receive security deposits")
    student_id, paise, day = _student(student_id), _paise(amount, "deposit"), _day(received_on, "Received on")
    if day > date.today().isoformat():
        raise ValidationError("A deposit cannot be dated in the future.")
    conn = get_connection()
    try:
        conn.execute("INSERT INTO deposits (student_id, amount_paise, received_on, received_by) VALUES (?,?,?,?)",
                     (student_id, paise, day, session.get_user()))
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValidationError("This student has already paid a deposit.")
    finally:
        conn.close()
    log_audit("Deposit", "Receive", str(student_id), "Success", f"Deposit {rupees(paise)} received.")


def refund_deposit(student_id) -> int:
    """Refund in full when the student has left the hostel and owes nothing. Returns the refunded paise."""
    _guard("refund security deposits")
    student_id = _student(student_id)
    conn = get_connection()
    try:
        dep = conn.execute("SELECT amount_paise, status FROM deposits WHERE student_id = ?", (student_id,)).fetchone()
        if dep is None:
            raise ValidationError("This student has no deposit on record.")
        if dep["status"] != "Held":
            raise ValidationError("This deposit was already refunded.")
        if conn.execute("SELECT 1 FROM allocations WHERE student_id = ? AND status = 'Active'", (student_id,)).fetchone():
            raise ValidationError("The student still has a room. Refund only after check-out.")
    finally:
        conn.close()
    owed = next((d["total_due"] for d in dues() if d["student_id"] == student_id), 0)
    if owed:
        raise ValidationError(f"Clear the unpaid dues of {rupees(owed)} before refunding the deposit.")
    conn = get_connection()
    try:
        conn.execute("UPDATE deposits SET status='Refunded', refunded_on=date('now') WHERE student_id=? AND status='Held'", (student_id,))
        conn.commit()
    finally:
        conn.close()
    log_audit("Deposit", "Refund", str(student_id), "Success", f"Deposit {rupees(dep['amount_paise'])} refunded.")
    return dep["amount_paise"]


def list_deposits() -> list:
    _guard("view deposits")
    rows = _rows("""SELECT d.student_id, s.name AS student_name, d.amount_paise, d.received_on, d.status, d.refunded_on,
                           EXISTS (SELECT 1 FROM allocations a WHERE a.student_id = d.student_id AND a.status = 'Active') AS has_room
                    FROM deposits d JOIN students s ON s.student_id = d.student_id ORDER BY d.status, d.received_on DESC""")
    for r in rows:
        r["amount"] = rupees(r["amount_paise"])
    return rows


# ------------------------------------------------------------ summary
def recent_payments(limit: int = 30) -> list:
    _guard("view payments")
    rows = _rows("""SELECT * FROM (
          SELECT c.paid_at AS paid_at, s.name AS student_name, c.head AS what, c.amount_paise, c.method, c.receipt_number
          FROM fee_charges c JOIN students s ON s.student_id = c.student_id WHERE c.status = 'Paid'
          UNION ALL SELECT f.paid_at, s.name, 'Fine', f.amount_paise, f.payment_method, f.receipt_number
          FROM fines f JOIN students s ON s.student_id = f.student_id WHERE f.status = 'Paid')
        ORDER BY paid_at DESC LIMIT ?""", (int(limit),))
    for r in rows:
        r["amount"] = rupees(r["amount_paise"])
    return localise_rows(rows, "paid_at")


def summary() -> dict:
    _guard("view the finance summary")
    paid = _rows("""SELECT paid_at, amount_paise FROM fee_charges WHERE status = 'Paid'
                    UNION ALL SELECT paid_at, amount_paise FROM fines WHERE status = 'Paid'""")
    paid = localise_rows(paid, "paid_at")
    today = date.today().isoformat()
    month = today[:7]
    d = dues()
    return {"collected_today": sum(p["amount_paise"] for p in paid if (p["paid_at"] or "")[:10] == today),
            "collected_month": sum(p["amount_paise"] for p in paid if (p["paid_at"] or "")[:7] == month),
            "outstanding": sum(x["total_due"] for x in d),
            "overdue_students": sum(1 for x in d if x["days_overdue"] > 0),
            "deposits_held": sum(x["amount_paise"] for x in list_deposits() if x["status"] == "Held")}
