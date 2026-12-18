"""Alumni / visiting guests ask for a guest-room stay; the Warden approves and hands over the room."""
import re
from datetime import date, datetime, timedelta

from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

MAX_AHEAD_DAYS = 180
OPEN_STATUSES = ("Requested", "Approved", "Checked In")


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


def _guest(action):
    session.require_roles(session.GUEST_ROLES, action)
    return session.get_user()


def _warden(action):
    session.require_roles(("Warden",), action)


def _end(arrive_on, nights) -> str:
    return (datetime.strptime(arrive_on, "%Y-%m-%d").date() + timedelta(days=int(nights))).isoformat()


# ---------------------------------------------------------------- guest side
def my_profile():
    user = _guest("view your profile")
    rows = _rows("SELECT * FROM guest_profiles WHERE username = ?", (user,))
    return rows[0] if rows else None


def save_profile(full_name, batch_year, organisation, phone) -> None:
    user = _guest("save your profile")
    full_name = " ".join(str(full_name or "").split())
    if not 2 <= len(full_name) <= 60:
        raise ValidationError("Name must be 2 to 60 characters.")
    try:
        batch_year = int(batch_year)
    except (TypeError, ValueError):
        raise ValidationError("Enter the batch year as a number.")
    if not 1990 <= batch_year <= date.today().year + 1:
        raise ValidationError("Enter a valid batch year.")
    organisation = " ".join(str(organisation or "").split())
    if len(organisation) > 80:
        raise ValidationError("Organisation must be 80 characters or fewer.")
    phone = str(phone or "").strip()
    if not re.fullmatch(r"\+?\d{10,13}", phone):
        raise ValidationError("Enter a phone number of 10 to 13 digits.")
    _exec("INSERT INTO guest_profiles (username, full_name, batch_year, organisation, phone) VALUES (?, ?, ?, ?, ?) "
          "ON CONFLICT(username) DO UPDATE SET full_name = excluded.full_name, batch_year = excluded.batch_year, "
          "organisation = excluded.organisation, phone = excluded.phone, updated_at = datetime('now')",
          (user, full_name, batch_year, organisation, phone))


def request_stay(arrive_on, nights, guests, purpose) -> int:
    user = _guest("request a stay")
    if my_profile() is None:
        raise ValidationError("Save your profile first.")
    try:
        day = datetime.strptime(str(arrive_on or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Enter the arrival date as YYYY-MM-DD.")
    if not date.today() <= day <= date.today() + timedelta(days=MAX_AHEAD_DAYS):
        raise ValidationError(f"Arrival must be between today and {MAX_AHEAD_DAYS} days from now.")
    try:
        nights, guests = int(nights), int(guests)
    except (TypeError, ValueError):
        raise ValidationError("Nights and guests must be numbers.")
    if not 1 <= nights <= 7:
        raise ValidationError("You can stay 1 to 7 nights.")
    if not 1 <= guests <= 4:
        raise ValidationError("Up to 4 guests per stay.")
    purpose = " ".join(str(purpose or "").split())
    if not 5 <= len(purpose) <= 200:
        raise ValidationError("Purpose must be 5 to 200 characters.")
    if len(_rows("SELECT 1 FROM guest_stays WHERE username = ? AND status IN ('Requested','Approved','Checked In')", (user,))) >= 2:
        raise ValidationError("You already have two open stays. Cancel one first.")
    cur = _exec("INSERT INTO guest_stays (username, arrive_on, nights, guests, purpose) VALUES (?, ?, ?, ?, ?)",
                (user, day.isoformat(), nights, guests, purpose))
    log_audit("GuestStay", "Request", str(cur.lastrowid), "Success", f"{nights} night(s) from {day.isoformat()}.")
    return cur.lastrowid


def my_stays() -> list:
    user = _guest("view your stays")
    return _rows("SELECT s.stay_id, s.arrive_on, s.nights, s.guests, s.purpose, s.status, s.note, r.label AS room FROM guest_stays s "
                 "LEFT JOIN guest_rooms r ON r.guest_room_id = s.guest_room_id WHERE s.username = ? ORDER BY s.stay_id DESC LIMIT 30", (user,))


def cancel_stay(stay_id) -> None:
    user = _guest("cancel a stay")
    stay_id = validate_record_id(stay_id, "Select a stay first.")
    cur = _exec("UPDATE guest_stays SET status = 'Cancelled' WHERE stay_id = ? AND username = ? AND status IN ('Requested','Approved')",
                (stay_id, user))
    if cur.rowcount == 0:
        raise ValidationError("This stay can no longer be cancelled.")


# ---------------------------------------------------------------- warden side
def list_stays(open_only=False) -> list:
    _warden("view guest stays")
    where = "WHERE s.status IN ('Requested','Approved','Checked In')" if open_only else ""
    return _rows(f"""SELECT s.*, COALESCE(p.full_name, s.username) AS guest_name, p.batch_year, p.phone, r.label AS room
                     FROM guest_stays s LEFT JOIN guest_profiles p ON p.username = s.username
                     LEFT JOIN guest_rooms r ON r.guest_room_id = s.guest_room_id {where}
                     ORDER BY (s.status = 'Requested') DESC, s.arrive_on LIMIT 300""")


def pending_count() -> int:
    _warden("view guest stays")
    return _rows("SELECT COUNT(*) AS n FROM guest_stays WHERE status = 'Requested'")[0]["n"]


def free_rooms(stay_id) -> list:
    _warden("view guest rooms")
    stay = _stay(stay_id)
    end = _end(stay["arrive_on"], stay["nights"])
    return _rows("""SELECT r.guest_room_id, r.label, r.beds FROM guest_rooms r WHERE r.beds >= ? AND NOT EXISTS (
                      SELECT 1 FROM guest_stays o WHERE o.guest_room_id = r.guest_room_id AND o.status IN ('Approved','Checked In')
                      AND o.stay_id != ? AND o.arrive_on < ? AND date(o.arrive_on, '+' || o.nights || ' days') > ?)
                    ORDER BY r.label""", (stay["guests"], stay["stay_id"], end, stay["arrive_on"]))


def _stay(stay_id) -> dict:
    stay_id = validate_record_id(stay_id, "Select a stay first.")
    rows = _rows("SELECT * FROM guest_stays WHERE stay_id = ?", (stay_id,))
    if not rows:
        raise ValidationError("This stay does not exist.")
    return rows[0]


def approve(stay_id, guest_room_id) -> None:
    _warden("approve a guest stay")
    stay = _stay(stay_id)
    if stay["status"] != "Requested":
        raise ValidationError("Only requested stays can be approved.")
    room_id = validate_record_id(guest_room_id, "Choose a guest room.")
    if room_id not in [r["guest_room_id"] for r in free_rooms(stay["stay_id"])]:
        raise ValidationError("That room is not free for these dates or is too small.")
    _exec("UPDATE guest_stays SET status = 'Approved', guest_room_id = ?, decided_by = ? WHERE stay_id = ?",
          (room_id, session.get_user(), stay["stay_id"]))
    log_audit("GuestStay", "Approve", str(stay["stay_id"]), "Success", "Guest stay approved.")


def decline(stay_id, reason) -> None:
    _warden("decline a guest stay")
    stay = _stay(stay_id)
    reason = " ".join(str(reason or "").split())
    if not 3 <= len(reason) <= 200:
        raise ValidationError("Give a reason of 3 to 200 characters.")
    if stay["status"] != "Requested":
        raise ValidationError("Only requested stays can be declined.")
    _exec("UPDATE guest_stays SET status = 'Declined', note = ?, decided_by = ? WHERE stay_id = ?", (reason, session.get_user(), stay["stay_id"]))


def check_in(stay_id) -> None:
    _warden("check a guest in")
    stay = _stay(stay_id)
    if stay["status"] != "Approved":
        raise ValidationError("Only approved stays can be checked in.")
    if stay["arrive_on"] > date.today().isoformat():
        raise ValidationError("This stay starts later; check-in opens on the arrival date.")
    _exec("UPDATE guest_stays SET status = 'Checked In' WHERE stay_id = ?", (stay["stay_id"],))


def check_out(stay_id) -> None:
    _warden("check a guest out")
    stay = _stay(stay_id)
    if stay["status"] != "Checked In":
        raise ValidationError("Only guests who are checked in can be checked out.")
    _exec("UPDATE guest_stays SET status = 'Checked Out' WHERE stay_id = ?", (stay["stay_id"],))
