"""Auditor / Internal Compliance: read-only exception checks on fees, deposits and stock, plus a findings register."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

AREAS = ("Finance", "Stock", "Records", "Other")
SEVERITIES = ("Low", "Medium", "High")

CHECKS = (
    ("Finance", "Fee marked paid without receipt or date", "High",
     "SELECT charge_id AS ref, 'Fee ' || charge_id || ' (' || head || ')' AS what FROM fee_charges "
     "WHERE status = 'Paid' AND (receipt_number IS NULL OR paid_at IS NULL)"),
    ("Finance", "Fine marked paid without receipt", "High",
     "SELECT fine_id AS ref, 'Fine ' || fine_id || ': ' || reason AS what FROM fines WHERE status = 'Paid' AND receipt_number IS NULL"),
    ("Finance", "Fee unpaid more than 30 days past due", "Medium",
     "SELECT charge_id AS ref, 'Fee ' || charge_id || ' due ' || due_date AS what FROM fee_charges "
     "WHERE status = 'Unpaid' AND due_date < date('now', '-30 days')"),
    ("Finance", "Deposit refunded without a refund date", "High",
     "SELECT deposit_id AS ref, 'Deposit ' || deposit_id AS what FROM deposits WHERE status = 'Refunded' AND refunded_on IS NULL"),
    ("Finance", "Deposit held for a student with no active room", "Medium",
     "SELECT d.deposit_id AS ref, 'Deposit ' || d.deposit_id || ' (student ' || d.student_id || ')' AS what FROM deposits d "
     "WHERE d.status = 'Held' AND NOT EXISTS (SELECT 1 FROM allocations a WHERE a.student_id = d.student_id AND a.status = 'Active')"),
    ("Stock", "Item at or below reorder level", "Low",
     "SELECT item_id AS ref, area || ': ' || name || ' (' || quantity || ' ' || unit || ')' AS what FROM stock_items "
     "WHERE reorder_level > 0 AND quantity <= reorder_level"),
    ("Stock", "Stock received with no cost recorded", "Medium",
     "SELECT m.move_id AS ref, i.name || ' received ' || m.quantity || ' on ' || substr(m.moved_at, 1, 10) AS what FROM stock_moves m "
     "JOIN stock_items i ON i.item_id = m.item_id WHERE m.kind = 'In' AND m.cost_paise = 0"),
    ("Records", "Resident with no contact number on record", "Low",
     "SELECT s.student_id AS ref, s.name AS what FROM students s JOIN allocations a ON a.student_id = s.student_id AND a.status = 'Active' "
     "WHERE COALESCE(TRIM(s.contact_number), '') = ''"),
)


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def _auditor(action):
    session.require_roles(session.AUDITOR_ROLES, action)


def run_checks() -> list:
    """One row per exception found: area, check, severity, ref, what."""
    _auditor("run compliance checks")
    out = []
    for area, name, severity, sql in CHECKS:
        for r in _rows(sql + " LIMIT 100"):
            out.append({"area": area, "check": name, "severity": severity, "ref": r["ref"], "what": r["what"]})
    return out


def check_summary() -> list:
    _auditor("run compliance checks")
    return [{"area": a, "check": n, "severity": s, "count": len(_rows(sql))} for a, n, s, sql in CHECKS]


def raise_finding(area, title, details, severity) -> int:
    _auditor("raise an audit finding")
    if area not in AREAS:
        raise ValidationError("Choose an area.")
    if severity not in SEVERITIES:
        raise ValidationError("Choose a severity.")
    title, details = " ".join(str(title or "").split()), " ".join(str(details or "").split())
    if not 3 <= len(title) <= 100:
        raise ValidationError("Title must be 3 to 100 characters.")
    if not 5 <= len(details) <= 500:
        raise ValidationError("Details must be 5 to 500 characters.")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO audit_findings (area, title, details, severity, raised_by) VALUES (?, ?, ?, ?, ?)",
                           (area, title, details, severity, session.get_user()))
        conn.commit()
        log_audit("AuditFinding", "Create", str(cur.lastrowid), "Success", f"{severity} {area}: {title}")
        return cur.lastrowid
    finally:
        conn.close()


def list_findings(open_only=False) -> list:
    _auditor("view audit findings")
    where = "WHERE status = 'Open'" if open_only else ""
    return _rows(f"SELECT * FROM audit_findings {where} ORDER BY (status = 'Open') DESC, "
                 "CASE severity WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END, finding_id DESC LIMIT 300")


def open_count() -> int:
    _auditor("view audit findings")
    return _rows("SELECT COUNT(*) AS n FROM audit_findings WHERE status = 'Open'")[0]["n"]


def close_finding(finding_id, note) -> None:
    _auditor("close an audit finding")
    finding_id = validate_record_id(finding_id, "Select a finding first.")
    note = " ".join(str(note or "").split())
    if not 3 <= len(note) <= 300:
        raise ValidationError("Closing note must be 3 to 300 characters.")
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE audit_findings SET status = 'Closed', closing_note = ?, closed_at = datetime('now') "
                           "WHERE finding_id = ? AND status = 'Open'", (note, finding_id))
        conn.commit()
        if cur.rowcount == 0:
            raise ValidationError("This finding is already closed.")
        log_audit("AuditFinding", "Close", str(finding_id), "Success", note)
    finally:
        conn.close()
