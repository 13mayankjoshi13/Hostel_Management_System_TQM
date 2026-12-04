"""Stock registers kept by the specialists: Parts (Maintenance), Supplies (Housekeeping), Mess stock (Mess)."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

AREA_OWNER = {"Parts": "Maintenance Staff", "Supplies": "Housekeeping Staff", "Mess": "Mess Staff"}


def _guard(area, action):
    if area not in AREA_OWNER:
        raise ValidationError("Unknown stock register.")
    session.require_roles((AREA_OWNER[area],), action)


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _qty(value, label, allow_zero=False) -> float:
    try:
        q = float(str(value).strip())
    except ValueError:
        raise ValidationError(f"{label} must be a number.")
    if q < 0 or (q == 0 and not allow_zero) or q > 100000:
        raise ValidationError(f"{label} must be more than 0 and at most 100000.")
    return round(q, 2)


def _rupees(value) -> int:
    if str(value or "").strip() == "":
        return 0
    try:
        r = float(str(value).strip())
    except ValueError:
        raise ValidationError("Cost must be a number.")
    if r < 0 or r > 10000000:
        raise ValidationError("Cost is out of range.")
    return int(round(r * 100))


def _item(area, item_id) -> dict:
    item_id = validate_record_id(item_id, "Select an item first.")
    rows = _rows("SELECT * FROM stock_items WHERE item_id = ? AND area = ?", (item_id, area))
    if not rows:
        raise ValidationError("That item is not in this register.")
    return rows[0]


def add_item(area, name, unit, quantity, reorder_level) -> int:
    _guard(area, "add stock items")
    name, unit = " ".join(str(name or "").split()), " ".join(str(unit or "").split())
    if len(name) < 2 or len(unit) < 1:
        raise ValidationError("Enter the item name and its unit.")
    qty, reorder = _qty(quantity, "Quantity", True), _qty(reorder_level, "Reorder level", True)
    conn = get_connection()
    try:
        try:
            cur = conn.execute("INSERT INTO stock_items (area, name, unit, quantity, reorder_level) VALUES (?,?,?,?,?)",
                               (area, name[:60], unit[:20], qty, reorder))
        except Exception:
            raise ValidationError("That item is already in the register.")
        item_id = cur.lastrowid
        if qty:
            conn.execute("INSERT INTO stock_moves (item_id, kind, quantity, note, moved_by) VALUES (?, 'In', ?, 'Opening stock', ?)",
                         (item_id, qty, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Stock", f"{area}Add", str(item_id), "Success", "Stock item added.")
    return item_id


def receive(area, item_id, quantity, cost="", note="") -> None:
    _guard(area, "record stock received")
    item = _item(area, item_id)
    qty, paise = _qty(quantity, "Quantity"), _rupees(cost)
    conn = get_connection()
    try:
        conn.execute("UPDATE stock_items SET quantity = quantity + ? WHERE item_id = ?", (qty, item["item_id"]))
        conn.execute("INSERT INTO stock_moves (item_id, kind, quantity, cost_paise, note, moved_by) VALUES (?, 'In', ?, ?, ?, ?)",
                     (item["item_id"], qty, paise, " ".join(str(note or "").split())[:100] or None, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Stock", f"{area}In", str(item["item_id"]), "Success", f"{qty} received.")


def use(area, item_id, quantity, note="") -> None:
    _guard(area, "issue stock")
    item = _item(area, item_id)
    qty = _qty(quantity, "Quantity")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE stock_items SET quantity = quantity - ? WHERE item_id = ? AND quantity >= ?", (qty, item["item_id"], qty))
        if cur.rowcount != 1:
            raise ValidationError(f"Only {item['quantity']:g} {item['unit']} of {item['name']} in stock.")
        conn.execute("INSERT INTO stock_moves (item_id, kind, quantity, note, moved_by) VALUES (?, 'Out', ?, ?, ?)",
                     (item["item_id"], qty, " ".join(str(note or "").split())[:100] or None, session.get_user()))
        conn.commit()
    finally:
        conn.close()
    log_audit("Stock", f"{area}Out", str(item["item_id"]), "Success", f"{qty} used.")


def list_items(area) -> list:
    _guard(area, "view this stock register")
    rows = _rows("SELECT * FROM stock_items WHERE area = ? ORDER BY name", (area,))
    for r in rows:
        r["low"] = r["quantity"] <= r["reorder_level"]
    return rows


def recent_moves(area, limit=30) -> list:
    _guard(area, "view stock movements")
    rows = _rows("""SELECT m.moved_at, i.name, m.kind, m.quantity, i.unit, m.cost_paise, m.note, m.moved_by
                    FROM stock_moves m JOIN stock_items i ON i.item_id = m.item_id WHERE i.area = ?
                    ORDER BY m.move_id DESC LIMIT ?""", (area, int(limit)))
    return localise_rows(rows, "moved_at")


def month_spend_paise(area) -> int:
    _guard(area, "view spending")
    return _rows("""SELECT COALESCE(SUM(m.cost_paise), 0) AS t FROM stock_moves m JOIN stock_items i ON i.item_id = m.item_id
                    WHERE i.area = ? AND m.kind = 'In' AND strftime('%Y-%m', m.moved_at) = strftime('%Y-%m', 'now')""", (area,))[0]["t"]


def low_count(area) -> int:
    return sum(1 for r in list_items(area) if r["low"])
