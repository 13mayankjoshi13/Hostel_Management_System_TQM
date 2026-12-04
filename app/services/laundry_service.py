"""Laundry: Housekeeping receives and tracks bundles; students see their own orders."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

FLOW = ("Received", "Washing", "Ready", "Collected")
MAX_ITEMS = 30


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _guard(action):
    session.require_roles(("Housekeeping Staff",), action)


def receive(student_id, items) -> int:
    _guard("receive laundry")
    student_id = validate_record_id(student_id, "Select a student first.")
    try:
        items = int(str(items).strip())
    except ValueError:
        raise ValidationError("Number of items must be a whole number.")
    if not 1 <= items <= MAX_ITEMS:
        raise ValidationError(f"A bundle can have 1 to {MAX_ITEMS} items.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO laundry_orders (student_id, items, received_by) VALUES (?,?,?)", (student_id, items, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Laundry", "Receive", str(cur.lastrowid), "Success", f"{items} items received.")
    return cur.lastrowid


def advance(order_id) -> str:
    """Move a bundle one step: Received, Washing, Ready, Collected."""
    _guard("update laundry")
    order_id = validate_record_id(order_id, "Select a bundle first.")
    rows = _rows("SELECT status FROM laundry_orders WHERE order_id = ?", (order_id,))
    if not rows or rows[0]["status"] == FLOW[-1]:
        raise ValidationError("That bundle is already collected or does not exist.")
    nxt = FLOW[FLOW.index(rows[0]["status"]) + 1]
    conn = get_connection()
    try:
        conn.execute("UPDATE laundry_orders SET status = ?, updated_at = datetime('now') WHERE order_id = ?", (nxt, order_id))
        conn.commit()
    finally:
        conn.close()
    log_audit("Laundry", "Advance", str(order_id), "Success", f"Bundle marked {nxt}.")
    return nxt


def list_orders(active_only=True, limit=200) -> list:
    _guard("view laundry")
    rows = _rows("""SELECT o.order_id, s.name AS student_name, o.items, o.status, o.received_at, o.updated_at
                    FROM laundry_orders o JOIN students s ON s.student_id = o.student_id
                    WHERE (? = 0 OR o.status != 'Collected') ORDER BY o.order_id DESC LIMIT ?""", (int(active_only), int(limit)))
    return localise_rows(rows, "received_at", "updated_at")


def student_options() -> list:
    _guard("view the student list")
    return _rows("SELECT student_id, name, registration_number FROM students ORDER BY name")


def ready_count() -> int:
    _guard("view laundry totals")
    return _rows("SELECT COUNT(*) AS n FROM laundry_orders WHERE status = 'Ready'")[0]["n"]


def my_orders() -> list:
    session.require_roles(("Student",), "view your laundry")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return localise_rows(_rows("SELECT order_id, items, status, received_at, updated_at FROM laundry_orders WHERE student_id = ? "
                               "ORDER BY order_id DESC", (sid,)), "received_at", "updated_at")
