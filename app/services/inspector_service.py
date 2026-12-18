"""External inspectors (Fire, Health, University) record visits; failed items become corrective actions the Warden resolves."""
from datetime import date, datetime, timedelta

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

CHECKLISTS = {
    "Fire": ("Fire extinguishers in date and accessible", "Emergency exits unblocked", "Fire alarm tested", "Evacuation plan displayed on each floor",
             "Electrical panels safe", "Assembly point marked"),
    "Health": ("Kitchen and mess hygiene", "Drinking water tested and clean", "Washrooms clean and stocked", "Pest control done this quarter",
               "First-aid kit stocked", "Waste segregation and disposal"),
    "University": ("Room allocation matches records", "Warden and staff duty registers kept", "Visitor register maintained",
                   "Discipline and complaint records up to date", "Fee and deposit receipts issued", "Anti-ragging notices displayed"),
}
OUTCOMES = ("Pass", "Fail", "NA")
DUE_DAYS = 14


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


def _inspector(action):
    session.require_roles(session.INSPECTOR_ROLES, action)


def _warden(action):
    session.require_roles(("Warden",), action)


def checklist(kind) -> tuple:
    if kind not in CHECKLISTS:
        raise ValidationError("Choose Fire, Health or University.")
    return CHECKLISTS[kind]


def record_visit(kind, visited_on, summary, outcomes) -> int:
    """outcomes: list of (outcome, remark), one per checklist item, in order."""
    _inspector("record an inspection")
    items = checklist(kind)
    try:
        day = datetime.strptime(str(visited_on or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Enter the visit date as YYYY-MM-DD.")
    if not date.today() - timedelta(days=30) <= day <= date.today():
        raise ValidationError("The visit date must be within the last 30 days and not in the future.")
    summary = " ".join(str(summary or "").split())
    if not 5 <= len(summary) <= 300:
        raise ValidationError("Summary must be 5 to 300 characters.")
    outcomes = list(outcomes)
    if len(outcomes) != len(items):
        raise ValidationError("Mark every checklist item.")
    clean, fails = [], 0
    for item, (outcome, remark) in zip(items, outcomes):
        remark = " ".join(str(remark or "").split())
        if outcome not in OUTCOMES:
            raise ValidationError(f"Mark '{item}' as Pass, Fail or NA.")
        if outcome == "Fail":
            fails += 1
            if len(remark) < 3:
                raise ValidationError(f"Add a remark for the failed item '{item}'.")
        if len(remark) > 200:
            raise ValidationError("Remarks must be 200 characters or fewer.")
        clean.append((item, outcome, remark))
    result = "Pass" if fails == 0 else "Conditional" if fails <= 2 else "Fail"
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO inspection_visits (kind, inspector, visited_on, summary, result) VALUES (?, ?, ?, ?, ?)",
                           (kind, session.get_user(), day.isoformat(), summary, result))
        vid = cur.lastrowid
        due = (day + timedelta(days=DUE_DAYS)).isoformat()
        for item, outcome, remark in clean:
            conn.execute("INSERT INTO inspection_items (visit_id, item, outcome, remark) VALUES (?, ?, ?, ?)", (vid, item, outcome, remark))
            if outcome == "Fail":
                conn.execute("INSERT INTO corrective_actions (visit_id, description, due_on) VALUES (?, ?, ?)", (vid, f"{item}: {remark}", due))
        conn.commit()
    finally:
        conn.close()
    log_audit("Inspection", "Record", str(vid), "Success", f"{kind} inspection: {result}, {fails} failed item(s).")
    return vid


def list_visits() -> list:
    _inspector("view inspection visits")
    return _rows("""SELECT v.*, (SELECT COUNT(*) FROM corrective_actions a WHERE a.visit_id = v.visit_id AND a.status != 'Verified') AS open_actions
                    FROM inspection_visits v ORDER BY v.visited_on DESC, v.visit_id DESC LIMIT 100""")


def followups(open_only=True) -> list:
    _inspector("view follow-ups")
    where = "WHERE a.status != 'Verified'" if open_only else ""
    return _rows(f"""SELECT a.*, v.kind, v.visited_on FROM corrective_actions a JOIN inspection_visits v ON v.visit_id = a.visit_id
                     {where} ORDER BY (a.status = 'Done') DESC, a.due_on LIMIT 300""")


def awaiting_verification_count() -> int:
    _inspector("view follow-ups")
    return _rows("SELECT COUNT(*) AS n FROM corrective_actions WHERE status = 'Done'")[0]["n"]


def _action(action_id, statuses):
    action_id = validate_record_id(action_id, "Select an action first.")
    marks = ",".join("?" * len(statuses))
    rows = _rows(f"SELECT * FROM corrective_actions WHERE action_id = ? AND status IN ({marks})", (action_id, *statuses))
    if not rows:
        raise ValidationError("This action is not in the right state for that step.")
    return rows[0]


def _note(value, label="Note"):
    value = " ".join(str(value or "").split())
    if not 3 <= len(value) <= 300:
        raise ValidationError(f"{label} must be 3 to 300 characters.")
    return value


def verify(action_id, note) -> None:
    _inspector("verify a corrective action")
    a = _action(action_id, ("Done",))
    _exec("UPDATE corrective_actions SET status = 'Verified', verify_note = ?, verified_at = datetime('now') WHERE action_id = ?",
          (_note(note), a["action_id"]))
    log_audit("Inspection", "Verify", str(a["action_id"]), "Success", "Corrective action verified.")


def reopen(action_id, note) -> None:
    _inspector("reopen a corrective action")
    a = _action(action_id, ("Done",))
    _exec("UPDATE corrective_actions SET status = 'Reopened', verify_note = ? WHERE action_id = ?", (_note(note), a["action_id"]))


def list_actions(open_only=True) -> list:
    _warden("view corrective actions")
    where = "WHERE a.status IN ('Open','Reopened')" if open_only else ""
    return _rows(f"""SELECT a.*, v.kind FROM corrective_actions a JOIN inspection_visits v ON v.visit_id = a.visit_id
                     {where} ORDER BY a.due_on LIMIT 300""")


def warden_open_count() -> int:
    _warden("view corrective actions")
    return _rows("SELECT COUNT(*) AS n FROM corrective_actions WHERE status IN ('Open','Reopened')")[0]["n"]


def mark_done(action_id, note) -> None:
    _warden("mark a corrective action done")
    a = _action(action_id, ("Open", "Reopened"))
    _exec("UPDATE corrective_actions SET status = 'Done', warden_note = ?, done_at = datetime('now') WHERE action_id = ?",
          (_note(note), a["action_id"]))
    log_audit("Inspection", "ActionDone", str(a["action_id"]), "Success", "Corrective action marked done.")
