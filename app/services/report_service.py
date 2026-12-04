"""Administrator reports centre: occupancy, dues, complaint performance, with CSV export."""
import csv

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit

REPORTS = ("Occupancy", "Fee dues", "Complaint performance")


def _guard():
    session.require_roles(session.ADMIN_ROLES, "open the reports centre")


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def occupancy() -> list:
    _guard()
    rows = _rows("""
        SELECT COALESCE(r.hostel_type, '-') AS hostel, r.floor AS floor, COUNT(DISTINCT r.room_id) AS rooms,
               SUM(r.capacity) AS beds, COUNT(a.allocation_id) AS occupied
        FROM rooms r LEFT JOIN allocations a ON a.room_id = r.room_id AND a.status = 'Active'
        GROUP BY r.hostel_type, r.floor ORDER BY r.hostel_type, r.floor""")
    # a LEFT JOIN multiplies capacity per allocation, so recompute beds from rooms alone
    beds = {(r["hostel"], r["floor"]): r["beds"] for r in _rows(
        "SELECT COALESCE(hostel_type, '-') AS hostel, floor, SUM(capacity) AS beds FROM rooms GROUP BY hostel_type, floor")}
    for r in rows:
        r["beds"] = beds.get((r["hostel"], r["floor"]), 0)
        r["vacant"] = max(0, r["beds"] - r["occupied"])
        r["percent"] = round(r["occupied"] / r["beds"] * 100) if r["beds"] else 0
    return rows


def fee_dues() -> list:
    _guard()
    return _rows("""
        SELECT s.name AS student, s.registration_number AS reg_no, COUNT(f.fine_id) AS unpaid_items,
               SUM(f.amount_paise) / 100.0 AS amount_due, MIN(f.created_at) AS oldest
        FROM fines f JOIN students s ON s.student_id = f.student_id
        WHERE f.status = 'Unpaid' GROUP BY s.student_id ORDER BY amount_due DESC""")


def complaint_performance() -> list:
    _guard()
    return _rows("""
        SELECT category, COUNT(*) AS total,
               SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved,
               SUM(CASE WHEN status != 'Resolved' THEN 1 ELSE 0 END) AS pending,
               ROUND(AVG(CASE WHEN resolved_at IS NOT NULL
                   THEN (julianday(resolved_at) - julianday(created_at)) * 24 END), 1) AS avg_hours
        FROM complaints GROUP BY category ORDER BY total DESC""")


def build(name: str) -> tuple:
    """(column titles, rows as tuples) for the named report."""
    if name == "Occupancy":
        data = occupancy()
        cols = ("Hostel", "Floor", "Rooms", "Beds", "Occupied", "Vacant", "Occupancy %")
        return cols, [(r["hostel"], r["floor"], r["rooms"], r["beds"], r["occupied"], r["vacant"], r["percent"]) for r in data]
    if name == "Fee dues":
        data = fee_dues()
        return (("Student", "Reg. No", "Unpaid items", "Amount due (Rs)", "Oldest"),
                [(r["student"], r["reg_no"], r["unpaid_items"], f"{r['amount_due']:.2f}", r["oldest"]) for r in data])
    if name == "Complaint performance":
        data = complaint_performance()
        return (("Category", "Total", "Resolved", "Pending", "Avg hours to resolve"),
                [(r["category"], r["total"], r["resolved"], r["pending"], "-" if r["avg_hours"] is None else r["avg_hours"]) for r in data])
    raise ValueError("Unknown report")


def export_csv(name: str, path: str) -> int:
    cols, rows = build(name)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        w.writerows(rows)
    log_audit("Reports", "Export", name, "Success", f"{name} report exported ({len(rows)} rows).")
    return len(rows)
