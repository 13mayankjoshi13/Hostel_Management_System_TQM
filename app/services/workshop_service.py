"""Maintenance Staff: work orders with priority and parts used."""
from app.database.db import get_connection
from app.services import complaint_service
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

PRIORITIES = ("Low", "Medium", "High", "Urgent")
_RANK = {"Urgent": 0, "High": 1, "Medium": 2, "Low": 3}


def _guard(action):
    session.require_roles(("Maintenance Staff",), action)


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def create_order(location, title, priority) -> int:
    _guard("create work orders")
    location, title = " ".join(str(location or "").split()), " ".join(str(title or "").split())
    if len(location) < 2 or len(title) < 4:
        raise ValidationError("Enter the location and what needs doing.")
    if priority not in PRIORITIES:
        raise ValidationError("Pick a priority.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO work_orders (location, title, priority, created_by) VALUES (?,?,?,?)",
                           (location[:60], title[:150], priority, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Workshop", "Create", str(cur.lastrowid), "Success", f"{priority} work order created.")
    return cur.lastrowid


def complaint_queue() -> list:
    """Open student complaints in the Maintenance categories that have no work order yet."""
    _guard("view maintenance complaints")
    return _rows("""SELECT c.complaint_id, c.category, c.description, c.status, s.name AS student_name,
                           (SELECT r.room_number FROM allocations a JOIN rooms r ON r.room_id = a.room_id
                            WHERE a.student_id = c.student_id AND a.status = 'Active') AS room_number
                    FROM complaints c JOIN students s ON s.student_id = c.student_id
                    WHERE c.category IN ({}) AND c.status IN ('Open','Assigned')
                      AND c.complaint_id NOT IN (SELECT complaint_id FROM work_orders WHERE complaint_id IS NOT NULL)
                    ORDER BY c.complaint_id""".format(",".join("?" * len(session.ROLE_CATEGORIES["Maintenance Staff"]))),
                 session.ROLE_CATEGORIES["Maintenance Staff"])


def create_from_complaint(complaint_id, priority) -> int:
    """Turn a student complaint into a work order. The complaint is picked up by the current user and closes when the order is done."""
    _guard("create work orders from complaints")
    complaint_id = validate_record_id(complaint_id, "Select a complaint first.")
    if priority not in PRIORITIES:
        raise ValidationError("Pick a priority.")
    match = [c for c in complaint_queue() if c["complaint_id"] == complaint_id]
    if not match:
        raise ValidationError("That complaint is not waiting for a work order.")
    c = match[0]
    if c["status"] == "Open":
        complaint_service.take_complaint(complaint_id)
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO work_orders (location, title, priority, created_by, complaint_id) VALUES (?,?,?,?,?)",
                           (c["room_number"] or "Hostel", f"{c['category']}: {c['description']}"[:150], priority, session.get_user(), complaint_id))
        conn.commit()
    finally:
        conn.close()
    log_audit("Workshop", "FromComplaint", str(cur.lastrowid), "Success", f"Work order created from complaint {complaint_id}.")
    return cur.lastrowid


def start(order_id) -> None:
    _guard("start work orders")
    order_id = validate_record_id(order_id, "Select a work order first.")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE work_orders SET status = 'In Progress' WHERE order_id = ? AND status = 'Open'", (order_id,))
        conn.commit()
    finally:
        conn.close()
    if cur.rowcount != 1:
        raise ValidationError("Only an open work order can be started.")


def complete(order_id, part_id=None, part_qty="") -> None:
    """Close a work order, optionally taking the part it used out of the Parts register."""
    _guard("complete work orders")
    from app.services import stock_service
    order_id = validate_record_id(order_id, "Select a work order first.")
    rows = _rows("SELECT status, complaint_id FROM work_orders WHERE order_id = ?", (order_id,))
    if not rows or rows[0]["status"] == "Done":
        raise ValidationError("That work order is already done or does not exist.")
    qty = 0.0
    if part_id:
        stock_service.use("Parts", part_id, part_qty, f"Work order #{order_id}")
        qty = float(part_qty)
    conn = get_connection()
    try:
        conn.execute("UPDATE work_orders SET status = 'Done', done_at = datetime('now'), part_id = ?, part_qty = ? WHERE order_id = ?",
                     (part_id or None, qty, order_id))
        conn.commit()
    finally:
        conn.close()
    if rows[0]["complaint_id"]:
        try:
            note = f"Fixed under work order #{order_id}" + (f", part used: {qty:g}" if qty else "")
            complaint_service.resolve_complaint(rows[0]["complaint_id"], note, via_work_order=True)
        except ValidationError:
            pass
    log_audit("Workshop", "Complete", str(order_id), "Success", "Work order completed.")


def list_orders(open_only=False, limit=200) -> list:
    _guard("view work orders")
    rows = _rows("""SELECT o.order_id, o.location, o.title, o.priority, o.status, o.created_at, o.done_at, o.part_qty, o.complaint_id,
                           i.name AS part_name, i.unit AS part_unit,
                           CAST(julianday('now') - julianday(o.created_at) AS INTEGER) AS age_days
                    FROM work_orders o LEFT JOIN stock_items i ON i.item_id = o.part_id
                    WHERE (? = 0 OR o.status != 'Done') ORDER BY o.order_id DESC LIMIT ?""", (int(open_only), int(limit)))
    rows.sort(key=lambda r: (r["status"] == "Done", _RANK[r["priority"]], -r["order_id"]))
    return localise_rows(rows, "created_at", "done_at")


def summary() -> dict:
    _guard("view work order totals")
    rows = _rows("SELECT priority, status FROM work_orders")
    return {"open": sum(1 for r in rows if r["status"] != "Done"),
            "urgent": sum(1 for r in rows if r["status"] != "Done" and r["priority"] in ("Urgent", "High"))}
