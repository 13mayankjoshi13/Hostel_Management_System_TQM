"""Lost and found: Security logs found items and returns them; students report losses and see what was found."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id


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


def _guard(action):
    session.require_roles(("Security Staff",), action)


def _text(value, label, minimum=3, maximum=150):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    return value[:maximum]


def _my_id() -> int:
    session.require_roles(("Student",), "use lost and found")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


# ------------------------------------------------------------ security
def log_found(description, location) -> int:
    _guard("log found items")
    cur = _exec("INSERT INTO lost_found (kind, description, location, handled_by) VALUES ('Found', ?, ?, ?)",
                (_text(description, "Description"), _text(location, "Where it was found", 2, 60), session.get_user()))
    log_audit("LostFound", "Found", str(cur.lastrowid), "Success", "Found item logged.")
    return cur.lastrowid


def return_item(item_id, student_id) -> None:
    _guard("hand back found items")
    item_id = validate_record_id(item_id, "Select an item first.")
    student_id = validate_record_id(student_id, "Select the student collecting it.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    cur = _exec("UPDATE lost_found SET status = 'Returned', student_id = ?, handled_by = ?, closed_at = datetime('now') "
                "WHERE item_id = ? AND kind = 'Found' AND status = 'Open'", (student_id, session.get_user(), item_id))
    if cur.rowcount != 1:
        raise ValidationError("Only an open found item can be handed back.")
    log_audit("LostFound", "Returned", str(item_id), "Success", "Found item handed back.")


def close_item(item_id) -> None:
    _guard("close lost and found entries")
    item_id = validate_record_id(item_id, "Select an item first.")
    cur = _exec("UPDATE lost_found SET status = 'Closed', handled_by = ?, closed_at = datetime('now') WHERE item_id = ? AND status = 'Open'",
                (session.get_user(), item_id))
    if cur.rowcount != 1:
        raise ValidationError("That entry is already closed.")


def list_items(open_only=True, limit=200) -> list:
    _guard("view lost and found")
    rows = _rows("""SELECT l.item_id, l.kind, l.description, l.location, l.status, l.created_at, s.name AS student_name,
                           CAST(julianday('now') - julianday(l.created_at) AS INTEGER) AS age_days
                    FROM lost_found l LEFT JOIN students s ON s.student_id = l.student_id
                    WHERE (? = 0 OR l.status = 'Open') ORDER BY l.item_id DESC LIMIT ?""", (int(open_only), int(limit)))
    return localise_rows(rows, "created_at")


def student_options() -> list:
    _guard("view the student list")
    return _rows("SELECT student_id, name, registration_number FROM students ORDER BY name")


def open_count() -> int:
    _guard("view lost and found totals")
    return _rows("SELECT COUNT(*) AS n FROM lost_found WHERE status = 'Open'")[0]["n"]


# ------------------------------------------------------------ student
def report_lost(description, location) -> int:
    sid = _my_id()
    cur = _exec("INSERT INTO lost_found (kind, description, location, student_id) VALUES ('Lost', ?, ?, ?)",
                (_text(description, "Description"), _text(location, "Where you lost it", 2, 60), sid))
    log_audit("LostFound", "Lost", str(cur.lastrowid), "Success", "Lost item reported.")
    return cur.lastrowid


def my_view() -> dict:
    sid = _my_id()
    mine = localise_rows(_rows("SELECT item_id, description, location, status, created_at FROM lost_found "
                               "WHERE kind = 'Lost' AND student_id = ? ORDER BY item_id DESC", (sid,)), "created_at")
    found = localise_rows(_rows("SELECT item_id, description, location, created_at FROM lost_found "
                                "WHERE kind = 'Found' AND status = 'Open' ORDER BY item_id DESC"), "created_at")
    return {"lost": mine, "found": found}
