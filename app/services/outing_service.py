"""Outings: a student asks, the Warden gets the guardian's permission and a pass is issued, Security checks it at the gate."""
import html
import os
import secrets
import tempfile
from datetime import datetime, timedelta

from app.database.db import get_connection
from app.services import gate_service
from app.utils import session
from app.utils.logging_service import log_audit, log_error
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

OUT_FROM, OUT_UNTIL = "06:00", "20:30"
LATEST_RETURN = "21:30"
MAX_AHEAD_DAYS = 7
LATE_GRACE_MINUTES = 15
MODES = ("Phone call", "Video call", "Written note from guardian")
RELATIONS = ("Father", "Mother", "Guardian", "Brother", "Sister", "Other")
_FMT = "%Y-%m-%d %H:%M"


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


def _text(value, label, minimum=3, maximum=120):
    value = " ".join(str(value or "").split())
    if len(value) < minimum:
        raise ValidationError(f"{label} must be at least {minimum} characters.")
    return value[:maximum]


def _stamp(value, label) -> datetime:
    try:
        return datetime.strptime(str(value or "").strip(), _FMT)
    except ValueError:
        raise ValidationError(f"{label} must look like 2026-12-31 17:30.")


def _my_id() -> int:
    session.require_roles(("Student",), "use outing passes")
    sid = session.get_student_id()
    if not sid:
        raise ValidationError("Your account is not linked to a student record.")
    return sid


def _warden(action):
    session.require_roles(("Warden",), action)


def _security(action):
    session.require_roles(("Security Staff",), action)


# ------------------------------------------------------------ guardian record (Warden)
def set_guardian(student_id, name, relation, phone) -> None:
    _warden("save guardian details")
    student_id = validate_record_id(student_id, "Select a student first.")
    if not _rows("SELECT 1 FROM students WHERE student_id = ?", (student_id,)):
        raise ValidationError("That student does not exist.")
    if relation not in RELATIONS:
        raise ValidationError("Pick the guardian's relation.")
    phone = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(phone) != 10 or phone[0] not in "6789":
        raise ValidationError("Guardian phone must be a 10-digit mobile number.")
    _exec("INSERT INTO guardians (student_id, name, relation, phone, updated_by) VALUES (?,?,?,?,?) "
          "ON CONFLICT(student_id) DO UPDATE SET name = excluded.name, relation = excluded.relation, phone = excluded.phone, "
          "updated_by = excluded.updated_by, updated_at = datetime('now')",
          (student_id, _text(name, "Guardian name", 2, 60), relation, phone, session.get_user()))
    log_audit("Outing", "Guardian", str(student_id), "Success", "Guardian details saved.")


def list_guardians() -> list:
    _warden("view guardian details")
    return _rows("""SELECT s.student_id, s.name AS student_name, g.name, g.relation, g.phone
                    FROM students s LEFT JOIN guardians g ON g.student_id = s.student_id ORDER BY s.name""")


# ------------------------------------------------------------ student
def request_outing(destination, purpose, out_at, return_by) -> int:
    sid = _my_id()
    destination, purpose = _text(destination, "Destination", 3, 80), _text(purpose, "Purpose", 3, 120)
    start, back = _stamp(out_at, "Leaving time"), _stamp(return_by, "Return time")
    now = datetime.now()
    if start < now - timedelta(minutes=5):
        raise ValidationError("The leaving time is already past.")
    if start > now + timedelta(days=MAX_AHEAD_DAYS):
        raise ValidationError(f"You can ask at most {MAX_AHEAD_DAYS} days ahead.")
    if not OUT_FROM <= start.strftime("%H:%M") <= OUT_UNTIL:
        raise ValidationError(f"Outings start between {OUT_FROM} and {OUT_UNTIL}.")
    if back.date() != start.date() or back <= start:
        raise ValidationError("Return on the same day, after you leave.")
    if back.strftime("%H:%M") > LATEST_RETURN:
        raise ValidationError(f"Return no later than {LATEST_RETURN}.")
    if not _rows("SELECT 1 FROM allocations WHERE student_id = ? AND status = 'Active'", (sid,)):
        raise ValidationError("Only students with a hostel room can request an outing.")
    guardian = _rows("SELECT name, phone FROM guardians WHERE student_id = ?", (sid,))
    if not guardian:
        raise ValidationError("No guardian is on file for you. Ask the Warden to add your guardian's details first.")
    if _rows("SELECT 1 FROM outings WHERE student_id = ? AND status IN ('Pending','Approved','Out')", (sid,)):
        raise ValidationError("You already have an outing waiting, approved or in progress.")
    cur = _exec("INSERT INTO outings (student_id, destination, purpose, out_at, return_by, guardian_name, guardian_phone) VALUES (?,?,?,?,?,?,?)",
                (sid, destination, purpose, start.strftime(_FMT), back.strftime(_FMT), guardian[0]["name"], guardian[0]["phone"]))
    log_audit("Outing", "Request", str(cur.lastrowid), "Success", "Outing requested.")
    return cur.lastrowid


def cancel(outing_id) -> None:
    sid = _my_id()
    outing_id = validate_record_id(outing_id, "Select an outing first.")
    cur = _exec("UPDATE outings SET status = 'Cancelled', decided_at = datetime('now') WHERE outing_id = ? AND student_id = ? "
                "AND status IN ('Pending','Approved')", (outing_id, sid))
    if cur.rowcount != 1:
        raise ValidationError("Only your own pending or approved outing can be cancelled.")
    log_audit("Outing", "Cancel", str(outing_id), "Success", "Outing cancelled.")


def _view(row: dict) -> dict:
    row["expired"] = row["status"] in ("Pending", "Approved") and row["return_by"] < datetime.now().strftime(_FMT)
    return row


def my_outings() -> list:
    sid = _my_id()
    return [_view(r) for r in _rows("SELECT outing_id, destination, purpose, out_at, return_by, status, permission_note, pass_number, pass_code, "
                                    "late FROM outings WHERE student_id = ? ORDER BY outing_id DESC", (sid,))]


def render_pass_html(outing_id) -> str:
    sid = _my_id()
    outing_id = validate_record_id(outing_id, "Select an outing first.")
    rows = _rows("""SELECT o.*, s.name, s.registration_number,
                           (SELECT r.room_number FROM allocations a JOIN rooms r ON r.room_id = a.room_id
                            WHERE a.student_id = s.student_id AND a.status = 'Active') AS room
                    FROM outings o JOIN students s ON s.student_id = o.student_id WHERE o.outing_id = ? AND o.student_id = ?""", (outing_id, sid))
    if not rows or rows[0]["status"] not in ("Approved", "Out", "Returned"):
        raise ValidationError("A pass is available only for an approved outing.")
    o, e = rows[0], html.escape
    data = [("Pass no.", o["pass_number"]), ("Verification code", o["pass_code"]), ("Student", o["name"]),
            ("Registration no.", o["registration_number"]), ("Room", o["room"] or "—"), ("Destination", o["destination"]),
            ("Purpose", o["purpose"]), ("Leave at", o["out_at"]), ("Return by", o["return_by"]),
            ("Permission", f"{o['guardian_name']} ({o['permission_mode']})"), ("Approved by", o["decided_by"])]
    body = "".join(f"<tr><th>{e(str(k))}</th><td>{e(str(v))}</td></tr>" for k, v in data)
    qr_markup = f"<p><strong>Gate QR</strong></p><p>{e(o.get('qr_token') or '')}</p>"
    try:
        import base64, io, qrcode
        image = qrcode.make(o.get("qr_token") or o["pass_number"])
        stream = io.BytesIO(); image.save(stream, format="PNG")
        qr_markup = '<p><strong>Scan at the gate</strong></p><img width="180" height="180" src="data:image/png;base64,' + base64.b64encode(stream.getvalue()).decode("ascii") + '">'
    except ImportError:
        pass
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Outing pass {e(o['pass_number'])}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:40px auto;max-width:560px;color:#111}}
h1{{font-size:20px;margin:0}}p.sub{{color:#555;margin:2px 0 20px}}table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:8px 6px;border-bottom:1px solid #ddd}}th{{width:40%;color:#555;font-weight:600}}
.foot{{margin-top:24px;color:#777;font-size:12px}}@media print{{body{{margin:0}}}}</style></head><body onload="window.print()">
<h1>Hostel Management System</h1><p class="sub">Outing pass</p><table>{body}</table>{qr_markup}
<p class="foot">Show this pass and the code at the gate. Valid only on the date above and only once. Return after the time shown is recorded as late.</p></body></html>"""


def print_pass(outing_id, folder=None) -> str:
    content = render_pass_html(outing_id)
    folder = folder or os.path.join(tempfile.gettempdir(), "HostelPasses")
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"outing_pass_{int(outing_id)}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as exc:
        log_error("Outing", "FileError", "Medium", "print_pass", status="Open", message_reference=str(exc))
        raise ValidationError("Could not save the pass file.")
    log_audit("Outing", "PrintPass", str(outing_id), "Success", "Pass generated.")
    return path


# ------------------------------------------------------------ warden
def list_requests(pending_only=True, limit=200) -> list:
    _warden("view outing requests")
    rows = _rows("""SELECT o.outing_id, s.name AS student_name, o.destination, o.purpose, o.out_at, o.return_by, o.status,
                           o.guardian_name, o.guardian_phone, o.permission_mode, o.pass_number, o.late, o.created_at
                    FROM outings o JOIN students s ON s.student_id = o.student_id
                    WHERE (? = 0 OR o.status = 'Pending') ORDER BY o.outing_id DESC LIMIT ?""", (int(pending_only), int(limit)))
    return localise_rows(rows, "created_at")


def grant(outing_id, mode, spoke_to, note="") -> str:
    """Record that the guardian gave permission and issue the pass. Returns the pass number."""
    _warden("approve outings")
    outing_id = validate_record_id(outing_id, "Select an outing first.")
    if mode not in MODES:
        raise ValidationError("Say how the guardian's permission was taken.")
    spoke_to = _text(spoke_to, "Who gave permission", 2, 60)
    rows = _rows("SELECT * FROM outings WHERE outing_id = ? AND status = 'Pending'", (outing_id,))
    if not rows:
        raise ValidationError("Only a pending request can be approved.")
    if rows[0]["return_by"] < datetime.now().strftime(_FMT):
        raise ValidationError("This outing time has already passed.")
    number = f"OUT-{datetime.now().year}-{outing_id:05d}"
    code = f"{secrets.randbelow(900000) + 100000}"
    qr_token = secrets.token_urlsafe(24)
    note = " ".join(str(note or "").split())[:150]
    _exec("UPDATE outings SET status = 'Approved', permission_mode = ?, permission_note = ?, decided_by = ?, decided_at = datetime('now'), "
          "pass_number = ?, pass_code = ?, qr_token = ? WHERE outing_id = ?",
          (mode, f"Spoke to {spoke_to}" + (f". {note}" if note else ""), session.get_user(), number, code, qr_token, outing_id))
    log_audit("Outing", "Grant", str(outing_id), "Success", f"Pass {number} issued.")
    return number


def deny(outing_id, reason) -> None:
    _warden("deny outings")
    outing_id = validate_record_id(outing_id, "Select an outing first.")
    reason = _text(reason, "Reason", 3, 150)
    cur = _exec("UPDATE outings SET status = 'Denied', permission_note = ?, decided_by = ?, decided_at = datetime('now') "
                "WHERE outing_id = ? AND status = 'Pending'", (reason, session.get_user(), outing_id))
    if cur.rowcount != 1:
        raise ValidationError("Only a pending request can be denied.")
    log_audit("Outing", "Deny", str(outing_id), "Success", "Outing denied.")


def warden_summary() -> dict:
    _warden("view outing totals")
    rows = _rows("SELECT status, late, out_at FROM outings")
    today = datetime.now().strftime("%Y-%m-%d")
    return {"pending": sum(1 for r in rows if r["status"] == "Pending"),
            "out_now": sum(1 for r in rows if r["status"] == "Out"),
            "late_30d": _rows("SELECT COUNT(*) AS n FROM outings WHERE late = 1 AND out_at >= date('now', '-30 days')")[0]["n"],
            "today": sum(1 for r in rows if r["out_at"].startswith(today) and r["status"] in ("Approved", "Out", "Returned"))}


# ------------------------------------------------------------ security
def find_pass(pass_number, code) -> dict:
    _security("check outing passes")
    pass_number = " ".join(str(pass_number or "").split()).upper()
    rows = _rows("""SELECT o.*, s.name AS student_name, s.registration_number FROM outings o JOIN students s ON s.student_id = o.student_id
                    WHERE o.pass_number = ?""", (pass_number,))
    if not rows or not secrets.compare_digest(str(rows[0]["pass_code"] or ""), str(code or "").strip()):
        raise ValidationError("Pass number and code do not match any pass.")
    return rows[0]


def mark_left(pass_number, code) -> None:
    _security("let students out on a pass")
    o = find_pass(pass_number, code)
    if o["status"] != "Approved":
        raise ValidationError(f"This pass is {o['status'].lower()} and cannot be used to leave.")
    now = datetime.now()
    if o["out_at"][:10] != now.strftime("%Y-%m-%d"):
        raise ValidationError(f"This pass is for {o['out_at'][:10]}, not today.")
    if now.strftime(_FMT) > o["return_by"]:
        raise ValidationError("The return time on this pass has already passed.")
    gate_service.log_movement(o["student_id"], "Out")
    _exec("UPDATE outings SET status = 'Out', left_at = datetime('now') WHERE outing_id = ? AND status = 'Approved'", (o["outing_id"],))
    log_audit("Outing", "Left", str(o["outing_id"]), "Success", "Student left on pass.")


def mark_returned(pass_number, code) -> bool:
    """Record the return. Returns True when the student came back late."""
    _security("let students in on a pass")
    o = find_pass(pass_number, code)
    if o["status"] != "Out":
        raise ValidationError(f"This pass is {o['status'].lower()}; the student is not marked out on it.")
    deadline = datetime.strptime(o["return_by"], _FMT) + timedelta(minutes=LATE_GRACE_MINUTES)
    late = int(datetime.now() > deadline)
    gate_service.log_movement(o["student_id"], "In")
    _exec("UPDATE outings SET status = 'Returned', returned_at = datetime('now'), late = ? WHERE outing_id = ? AND status = 'Out'",
          (late, o["outing_id"]))
    log_audit("Outing", "Returned", str(o["outing_id"]), "Success", "Student returned" + (" late." if late else "."))
    return bool(late)


def todays_passes() -> list:
    _security("view today's passes")
    today = datetime.now().strftime("%Y-%m-%d")
    rows = _rows("""SELECT o.outing_id, s.name AS student_name, o.pass_number, o.destination, o.out_at, o.return_by, o.status, o.late
                    FROM outings o JOIN students s ON s.student_id = o.student_id
                    WHERE substr(o.out_at, 1, 10) = ? AND o.status IN ('Approved','Out','Returned') OR o.status = 'Out'
                    ORDER BY o.out_at""", (today,))
    now = datetime.now().strftime(_FMT)
    for r in rows:
        r["overdue"] = r["status"] == "Out" and r["return_by"] < now
    return rows


def security_summary() -> dict:
    rows = todays_passes()
    return {"expected_out": sum(1 for r in rows if r["status"] == "Approved"), "out_now": sum(1 for r in rows if r["status"] == "Out"),
            "overdue": sum(1 for r in rows if r["overdue"])}


def find_qr(token) -> dict:
    _security("scan outing QR passes")
    token = str(token or "").strip()
    if len(token) < 20 or len(token) > 100:
        raise ValidationError("Scan a valid outing QR code.")
    rows = _rows("SELECT o.*,s.name AS student_name,s.registration_number FROM outings o JOIN students s ON s.student_id=o.student_id WHERE o.qr_token=?", (token,))
    if not rows:
        raise ValidationError("This QR code is invalid or has been revoked.")
    return rows[0]

def mark_left_qr(token) -> None:
    o=find_qr(token)
    mark_left(o["pass_number"],o["pass_code"])

def mark_returned_qr(token) -> bool:
    o=find_qr(token)
    return mark_returned(o["pass_number"],o["pass_code"])
