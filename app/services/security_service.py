"""Super Admin security centre: locked accounts, forced resets, disabling accounts, security events."""
import secrets
import string

from app.database.db import get_connection
from app.services import auth_service, audit_service
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.timefmt import localise_rows
from app.utils.validation import ValidationError, validate_record_id

SECURITY_ACTIONS = ("LoginFailed", "Lockout", "LoginBlocked", "AccessDenied", "LoginWrongPanel", "ChangePassword",
                    "Disable", "Enable", "Unlock", "ForceReset")


def _guard(action):
    session.require_roles(session.SUPER_ROLES, action)


def list_accounts() -> list:
    _guard("view the security centre")
    conn = get_connection()
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT user_id, username, role, status, failed_attempts, locked_until, must_change_password "
            "FROM users ORDER BY role, username")]
    finally:
        conn.close()
    from datetime import datetime
    now = datetime.now()
    for r in rows:
        r["locked"] = bool(r["locked_until"]) and datetime.fromisoformat(r["locked_until"]) > now
    return rows


def _target(conn, user_id):
    user_id = validate_record_id(user_id, "Select an account first.")
    row = conn.execute("SELECT user_id, username, role FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise ValidationError("That account does not exist.")
    return row


def unlock(user_id) -> None:
    _guard("unlock accounts")
    conn = get_connection()
    try:
        row = _target(conn, user_id)
        conn.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE user_id = ?", (row["user_id"],))
        conn.commit()
        log_audit("Security", "Unlock", str(row["user_id"]), "Success", f"Unlocked '{row['username']}'.")
    finally:
        conn.close()


def set_enabled(user_id, enabled: bool) -> None:
    _guard("disable or enable accounts")
    conn = get_connection()
    try:
        row = _target(conn, user_id)
        if row["username"] == session.get_user():
            raise ValidationError("You cannot disable your own account.")
        if not enabled and row["role"] in session.SUPER_ROLES:
            left = conn.execute("SELECT COUNT(*) AS n FROM users WHERE role = 'Super Admin' AND status = 'Active' "
                                "AND user_id != ?", (row["user_id"],)).fetchone()["n"]
            if left == 0:
                raise ValidationError("At least one Super Admin account must stay active.")
        conn.execute("UPDATE users SET status = ? WHERE user_id = ?", ("Active" if enabled else "Disabled", row["user_id"]))
        conn.commit()
        log_audit("Security", "Enable" if enabled else "Disable", str(row["user_id"]), "Success",
                  f"{'Enabled' if enabled else 'Disabled'} '{row['username']}'.")
    finally:
        conn.close()


def force_reset(user_id) -> str:
    """Give the account a one-time temporary password and require a change at next login."""
    _guard("reset passwords")
    conn = get_connection()
    try:
        row = _target(conn, user_id)
    finally:
        conn.close()
    alphabet = string.ascii_letters + string.digits
    temp = "Tmp" + "".join(secrets.choice(alphabet) for _ in range(9)) + "9"
    auth_service.change_password(row["user_id"], temp)
    unlock(row["user_id"])
    log_audit("Security", "ForceReset", str(row["user_id"]), "Success", f"Temporary password issued to '{row['username']}'.")
    return temp


def recent_events(limit: int = 100) -> list:
    _guard("view security events")
    rows = [r for r in audit_service.read_audit_log(limit=2000)
            if r.get("action") in SECURITY_ACTIONS or r.get("module") in ("Security", "Auth") and r.get("status") == "Failure"]
    return rows[:limit]


def summary() -> dict:
    accounts = list_accounts()
    events = recent_events(500)
    return {"accounts": len(accounts), "locked": sum(1 for a in accounts if a["locked"]),
            "disabled": sum(1 for a in accounts if a["status"] == "Disabled"),
            "failed_logins": sum(1 for e in events if e.get("action") == "LoginFailed"),
            "must_change": sum(1 for a in accounts if a["must_change_password"])}
