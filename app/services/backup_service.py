"""Database backup, integrity check and restore (Super Admin only)."""
import os
import re
import sqlite3
from datetime import datetime

from app.database import db
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError

_NAME = re.compile(r"^hostel_\d{8}_\d{6}(_[a-z0-9]+)?\.db$")


def backup_dir(create: bool = False) -> str:
    path = os.path.join(os.path.dirname(os.path.abspath(db.DATABASE_PATH)), "backups")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def _guard(action):
    session.require_roles(session.SUPER_ROLES, action)


def create_backup(tag: str = "") -> str:
    _guard("create backups")
    tag = re.sub(r"[^a-z0-9]", "", (tag or "").lower())[:12]
    name = f"hostel_{datetime.now():%Y%m%d_%H%M%S}" + (f"_{tag}" if tag else "") + ".db"
    target = os.path.join(backup_dir(create=True), name)
    src = sqlite3.connect(db.DATABASE_PATH)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    log_audit("Backup", "Create", name, "Success", f"Backup {name} created.")
    return name


def list_backups() -> list:
    _guard("view backups")
    out = []
    if not os.path.isdir(backup_dir()):
        return out
    for name in sorted(os.listdir(backup_dir()), reverse=True):
        if _NAME.match(name):
            p = os.path.join(backup_dir(), name)
            out.append({"name": name, "size_kb": max(1, os.path.getsize(p) // 1024),
                        "created": datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M:%S")})
    return out


def verify(path: str = None) -> bool:
    _guard("check the database")
    conn = sqlite3.connect(path or db.DATABASE_PATH)
    try:
        return conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        conn.close()


def restore_backup(name: str) -> str:
    """Replace the live database with a backup. A safety backup of the current data is made first."""
    _guard("restore backups")
    if not _NAME.match(name or ""):
        raise ValidationError("Select a backup first.")
    source = os.path.join(backup_dir(), name)
    if not os.path.isfile(source):
        raise ValidationError("That backup file no longer exists.")
    if not verify(source):
        raise ValidationError("That backup failed the integrity check and was not restored.")
    safety = create_backup("prerestore")
    src = sqlite3.connect(source)
    dst = sqlite3.connect(db.DATABASE_PATH)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    log_audit("Backup", "Restore", name, "Success", f"Restored {name}. Previous data saved as {safety}.")
    return safety


def table_counts() -> list:
    _guard("view database statistics")
    conn = sqlite3.connect(db.DATABASE_PATH)
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return [(t, conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]) for t in tables]
    finally:
        conn.close()


def database_size_kb() -> int:
    _guard("view database statistics")
    return max(1, os.path.getsize(db.DATABASE_PATH) // 1024)
