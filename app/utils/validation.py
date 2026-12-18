"""
Strict Validation (Q09 feature #2 / Poka-Yoke - Error Prevention).

All validation happens BEFORE any database write. Every function raises
ValidationError with a clear, user-facing message on failure and returns
the cleaned value on success, so callers can do:

    name = validate_student_name(raw_name)

instead of checking booleans everywhere.
"""
import unicodedata
from datetime import date, datetime, timedelta


class ValidationError(Exception):
    """Raised when input fails a business validation rule."""
    pass


def validate_student_name(name: str) -> str:
    if name is None or not str(name).strip():
        raise ValidationError("Student name cannot be empty.")
    name = unicodedata.normalize("NFC", " ".join(str(name).split()))
    if len(name) < 2:
        raise ValidationError("Student name must be at least 2 characters long.")
    if len(name) > 100:
        raise ValidationError("Student name cannot exceed 100 characters.")
    if not all(ch.isalpha() or ch.isspace() or ch in ".'-" or unicodedata.category(ch).startswith("M") for ch in name):
        raise ValidationError("Student name contains invalid characters.")
    if not name[0].isalpha():
        raise ValidationError("Student name must start with a letter.")
    return name


def validate_registration_number(reg_no: str) -> str:
    if reg_no is None or not str(reg_no).strip():
        raise ValidationError("Registration number cannot be empty.")
    reg_no = str(reg_no).strip()
    if len(reg_no) < 3 or len(reg_no) > 30:
        raise ValidationError("Registration number must be between 3 and 30 characters.")
    if not all(ch.isascii() and ch.isalnum() for ch in reg_no):
        raise ValidationError("Registration number must be letters and digits only (A-Z, 0-9).")
    if set(reg_no) == {"0"}:
        raise ValidationError("Registration number cannot be all zeros.")
    return reg_no.upper()


def validate_contact_number(contact: str) -> str:
    if contact is None or not str(contact).strip():
        raise ValidationError("Contact number cannot be empty.")
    contact = "".join(ch for ch in str(contact) if ch not in " -()").strip()
    if contact.startswith("+91"):
        contact = contact[3:]
    elif contact.startswith("0091"):
        contact = contact[4:]
    elif len(contact) == 12 and contact.startswith("91"):
        contact = contact[2:]
    elif len(contact) == 11 and contact.startswith("0"):
        contact = contact[1:]
    if not (contact.isascii() and contact.isdigit()):
        raise ValidationError("Contact number must contain digits only.")
    if len(contact) != 10:
        raise ValidationError("Contact number must be exactly 10 digits.")
    if contact[0] not in "6789":
        raise ValidationError("Contact number must start with 6, 7, 8 or 9.")
    return contact


def validate_room_number(room_no: str) -> str:
    if room_no is None or not str(room_no).strip():
        raise ValidationError("Room number cannot be empty.")
    room_no = str(room_no).strip()
    if len(room_no) > 10:
        raise ValidationError("Room number cannot exceed 10 characters.")
    if not all(ch.isascii() and ch.isalnum() for ch in room_no):
        raise ValidationError("Room number must be letters and digits only (A-Z, 0-9).")
    return room_no.upper()


def validate_record_id(value, message: str) -> int:
    """Whole-number record id; rejects bools and fractional values instead of truncating them."""
    if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
        raise ValidationError(message)
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(message)


def validate_capacity(capacity) -> int:
    if isinstance(capacity, bool) or (isinstance(capacity, float) and not capacity.is_integer()):
        raise ValidationError("Room capacity must be a whole number.")
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        raise ValidationError("Room capacity must be a whole number.")
    if capacity <= 0:
        raise ValidationError("Room capacity must be greater than 0.")
    if capacity > 10:
        raise ValidationError("Room capacity cannot exceed 10.")
    return capacity


def validate_complaint_category(category: str) -> str:
    allowed = {"Maintenance", "Washroom", "Cleanliness", "Noise", "Security", "Food", "Other"}
    if category is None or not str(category).strip():
        raise ValidationError("Complaint category cannot be empty.")
    category = str(category).strip().capitalize()
    if category not in allowed:
        raise ValidationError(f"Complaint category must be one of: {', '.join(sorted(allowed))}.")
    return category


def validate_complaint_description(description: str) -> str:
    if description is None or not str(description).strip():
        raise ValidationError("Complaint description cannot be empty.")
    description = str(description).strip()
    if len(description) < 5:
        raise ValidationError("Complaint description must be at least 5 characters long.")
    if len(description) > 500:
        raise ValidationError("Complaint description cannot exceed 500 characters.")
    return description


MAX_LEAVE_DAYS = 180


def validate_leave_dates(from_date: str, to_date: str) -> tuple:
    try:
        start = datetime.strptime(str(from_date).strip(), "%Y-%m-%d").date()
        end = datetime.strptime(str(to_date).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Dates must be in YYYY-MM-DD format.")
    if end < start:
        raise ValidationError("The leave end date cannot be before the start date.")
    if (end - start).days > MAX_LEAVE_DAYS:
        raise ValidationError(f"A leave cannot be longer than {MAX_LEAVE_DAYS} days.")
    today = date.today()
    if start < today - timedelta(days=365) or end > today + timedelta(days=365):
        raise ValidationError("Leave dates must be within one year of today.")
    return start.isoformat(), end.isoformat()


def validate_leave_reason(reason: str) -> str:
    if reason is None or not str(reason).strip():
        raise ValidationError("Leave reason cannot be empty.")
    reason = str(reason).strip()
    if len(reason) < 3:
        raise ValidationError("Leave reason must be at least 3 characters long.")
    if len(reason) > 200:
        raise ValidationError("Leave reason cannot exceed 200 characters.")
    return reason


EVENT_WINDOW_YEARS = 5


def validate_event_date(value: str) -> str:
    try:
        parsed = datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Date must be in YYYY-MM-DD format.")
    today = date.today()
    if abs(parsed.year - today.year) > EVENT_WINDOW_YEARS:
        raise ValidationError(f"Event date must be within {EVENT_WINDOW_YEARS} years of today.")
    return parsed.isoformat()


def validate_event_title(title: str) -> str:
    if title is None or not str(title).strip():
        raise ValidationError("Event title cannot be empty.")
    title = " ".join(str(title).split())
    if len(title) < 3:
        raise ValidationError("Event title must be at least 3 characters long.")
    if len(title) > 60:
        raise ValidationError("Event title cannot exceed 60 characters.")
    return title


def validate_event_kind(kind: str) -> str:
    allowed = ["Holiday", "Hostel Event", "Exam"]
    kind = str(kind).strip() if kind is not None else ""
    for option in allowed:
        if kind.lower() == option.lower():
            return option
    raise ValidationError(f"Event type must be one of: {', '.join(allowed)}.")


def validate_assigned_to(name: str) -> str:
    if name is None or not str(name).strip():
        raise ValidationError("Assigned staff name cannot be empty.")
    name = unicodedata.normalize("NFC", str(name).strip())
    if len(name) < 2 or len(name) > 50:
        raise ValidationError("Assigned staff name must be between 2 and 50 characters.")
    if not all(ch.isalpha() or ch.isspace() or ch in ".'-" or unicodedata.category(ch).startswith("M") for ch in name):
        raise ValidationError("Assigned staff name contains invalid characters.")
    return name


WORKER_TRADES = ("Cleaner", "Electrician", "Plumber", "Carpenter", "Security", "Cook", "Gardener", "Other")


def validate_worker_name(name: str) -> str:
    try:
        return validate_assigned_to(name)
    except ValidationError as exc:
        raise ValidationError(str(exc).replace("Assigned staff name", "Worker name"))


def validate_worker_trade(trade: str) -> str:
    if trade not in WORKER_TRADES:
        raise ValidationError(f"Worker role must be one of: {', '.join(WORKER_TRADES)}.")
    return trade


def validate_fine_reason(reason: str) -> str:
    if reason is None or not str(reason).strip():
        raise ValidationError("Fine reason cannot be empty.")
    reason = " ".join(str(reason).split())
    if len(reason) < 3 or len(reason) > 200:
        raise ValidationError("Fine reason must be between 3 and 200 characters.")
    return reason


MAX_FINE_RUPEES = 50000


def validate_fine_amount(amount) -> int:
    """Rupees as typed (e.g. '250' or '250.50') -> whole paise. At most two decimals, 1 to 50,000 rupees."""
    from decimal import Decimal, InvalidOperation

    if isinstance(amount, bool) or amount is None:
        raise ValidationError("Enter the fine amount in rupees.")
    text = str(amount).strip().replace(",", "").lstrip("₹").strip()
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValidationError("Enter the fine amount in rupees, for example 250 or 250.50.")
    if not value.is_finite() or value != value.quantize(Decimal("0.01")):
        raise ValidationError("The fine amount can have at most two decimal places.")
    if value < 1 or value > MAX_FINE_RUPEES:
        raise ValidationError(f"The fine amount must be between 1 and {MAX_FINE_RUPEES:,} rupees.")
    return int(value * 100)


def validate_resolution_notes(notes: str) -> str:
    if notes is None or not str(notes).strip():
        raise ValidationError("Resolution notes cannot be empty.")
    notes = str(notes).strip()
    if len(notes) < 5:
        raise ValidationError("Resolution notes must be at least 5 characters long.")
    if len(notes) > 500:
        raise ValidationError("Resolution notes cannot exceed 500 characters.")
    return notes


def validate_username(username: str) -> str:
    if username is None or not str(username).strip():
        raise ValidationError("Username cannot be empty.")
    username = str(username).strip()
    if len(username) < 3 or len(username) > 30:
        raise ValidationError("Username must be between 3 and 30 characters.")
    if not all((ch.isascii() and ch.isalnum()) or ch == "_" for ch in username):
        raise ValidationError("Username may only contain letters, numbers, and underscores.")
    return username


def validate_password(password: str) -> str:
    if password is None or not str(password):
        raise ValidationError("Password cannot be empty.")
    if len(password) < 6:
        raise ValidationError("Password must be at least 6 characters long.")
    if not any(ch.isdigit() for ch in password):
        raise ValidationError("Password must contain at least one digit.")
    if not any(ch.isalpha() for ch in password):
        raise ValidationError("Password must contain at least one letter.")
    return password


def validate_role(role: str) -> str:
    allowed = ("Super Admin", "Administrator", "Warden", "Staff", "Mess Staff", "Maintenance Staff",
               "Security Staff", "Housekeeping Staff", "Accountant", "Head Warden", "Counsellor", "Mess Committee", "Auditor", "Alumni", "Inspector", "Student", "Parent")
    if role is None or not str(role).strip():
        raise ValidationError("Role cannot be empty.")
    match = {name.lower(): name for name in allowed}.get(" ".join(str(role).split()).lower())
    if match is None:
        raise ValidationError(f"Role must be one of: {', '.join(allowed)}.")
    return match


def validate_bug_module(module: str) -> str:
    allowed = {"Student", "Room", "Allocation", "Complaint", "Database", "UI", "Other"}
    if module is None or not str(module).strip():
        raise ValidationError("Module cannot be empty.")
    raw = str(module).strip()
    module = "UI" if raw.upper() == "UI" else raw.capitalize()
    if module not in allowed:
        raise ValidationError(f"Module must be one of: {', '.join(sorted(allowed))}.")
    return module


def validate_bug_category(category: str) -> str:
    allowed = {"Functional", "UI/UX", "Validation", "Performance", "Data Integrity", "Security", "Other"}
    if category is None or not str(category).strip():
        raise ValidationError("Bug category cannot be empty.")
    category = str(category).strip()
    if category not in allowed:
        raise ValidationError(f"Bug category must be one of: {', '.join(sorted(allowed))}.")
    return category


def validate_bug_title(title: str) -> str:
    if title is None or not str(title).strip():
        raise ValidationError("Bug title cannot be empty.")
    title = str(title).strip()
    if len(title) < 5:
        raise ValidationError("Bug title must be at least 5 characters long.")
    if len(title) > 120:
        raise ValidationError("Bug title cannot exceed 120 characters.")
    return title


def validate_bug_description(description: str) -> str:
    if description is None or not str(description).strip():
        raise ValidationError("Bug description cannot be empty.")
    description = str(description).strip()
    if len(description) < 5:
        raise ValidationError("Bug description must be at least 5 characters long.")
    if len(description) > 500:
        raise ValidationError("Bug description cannot exceed 500 characters.")
    return description


def validate_severity(severity: str) -> str:
    allowed = {"Low", "Medium", "High", "Critical"}
    if severity is None or not str(severity).strip():
        raise ValidationError("Severity cannot be empty.")
    severity = str(severity).strip().capitalize()
    if severity not in allowed:
        raise ValidationError(f"Severity must be one of: {', '.join(sorted(allowed))}.")
    return severity


def validate_priority(priority: str) -> str:
    allowed = {"Low", "Medium", "High"}
    if priority is None or not str(priority).strip():
        raise ValidationError("Priority cannot be empty.")
    priority = str(priority).strip().capitalize()
    if priority not in allowed:
        raise ValidationError(f"Priority must be one of: {', '.join(sorted(allowed))}.")
    return priority


def validate_root_cause(text: str) -> str:
    if text is None or not str(text).strip():
        raise ValidationError("Root cause cannot be empty.")
    text = str(text).strip()
    if len(text) < 5:
        raise ValidationError("Root cause must be at least 5 characters long.")
    if len(text) > 300:
        raise ValidationError("Root cause cannot exceed 300 characters.")
    return text


def validate_corrective_action(text: str) -> str:
    if text is None or not str(text).strip():
        raise ValidationError("Corrective action cannot be empty.")
    text = str(text).strip()
    if len(text) < 5:
        raise ValidationError("Corrective action must be at least 5 characters long.")
    if len(text) > 300:
        raise ValidationError("Corrective action cannot exceed 300 characters.")
    return text


def validate_test_case(text: str) -> str:
    if text is None or not str(text).strip():
        raise ValidationError("Test case reference cannot be empty.")
    text = str(text).strip()
    if len(text) < 3:
        raise ValidationError("Test case reference must be at least 3 characters long.")
    if len(text) > 300:
        raise ValidationError("Test case reference cannot exceed 300 characters.")
    return text


def validate_room_type(room_type: str) -> str:
    allowed = {"Single", "Double", "Triple", "Dormitory"}
    if room_type is None or not str(room_type).strip():
        raise ValidationError("Room type cannot be empty.")
    room_type = str(room_type).strip().capitalize()
    if room_type not in allowed:
        raise ValidationError(f"Room type must be one of: {', '.join(sorted(allowed))}.")
    return room_type


_CAPACITY_BY_TYPE = {"Single": (1, 1), "Double": (2, 2), "Triple": (3, 3), "Dormitory": (4, 10)}


def validate_type_capacity(room_type: str, capacity: int) -> None:
    low, high = _CAPACITY_BY_TYPE[room_type]
    if not low <= capacity <= high:
        expected = str(low) if low == high else f"{low} to {high}"
        raise ValidationError(f"A {room_type} room must have capacity {expected}, not {capacity}.")


GENDERS = ("Male", "Female")
HOSTEL_TYPES = ("Boys", "Girls")
ATTENDANCE_STATUSES = ("Present", "Absent")
NOTICE_AUDIENCES = ("All", "Boys", "Girls", "Student")


def validate_gender(gender, required: bool = True):
    if gender is None or str(gender).strip() == "":
        if required:
            raise ValidationError("Select the student's gender.")
        return None
    if gender not in GENDERS:
        raise ValidationError(f"Gender must be one of: {', '.join(GENDERS)}.")
    return gender


def validate_hostel_type(hostel_type, required: bool = False):
    if hostel_type is None or str(hostel_type).strip() == "":
        if required:
            raise ValidationError("Select Boys or Girls hostel.")
        return None
    if hostel_type not in HOSTEL_TYPES:
        raise ValidationError(f"Hostel must be one of: {', '.join(HOSTEL_TYPES)}.")
    return hostel_type


def validate_floor(floor) -> int:
    if floor is None or str(floor).strip() == "":
        return 0
    if isinstance(floor, bool) or (isinstance(floor, float) and not floor.is_integer()):
        raise ValidationError("Floor must be a whole number (0 = ground floor).")
    try:
        value = int(str(floor).strip())
    except ValueError:
        raise ValidationError("Floor must be a whole number (0 = ground floor).")
    if not 0 <= value <= 20:
        raise ValidationError("Floor must be between 0 (ground) and 20.")
    return value


def validate_notice_title(title: str) -> str:
    if title is None or not str(title).strip():
        raise ValidationError("Notice title cannot be empty.")
    title = " ".join(str(title).split())
    if len(title) < 3 or len(title) > 100:
        raise ValidationError("Notice title must be between 3 and 100 characters.")
    return title


def validate_notice_body(body: str) -> str:
    if body is None or not str(body).strip():
        raise ValidationError("Notice text cannot be empty.")
    body = str(body).strip()
    if len(body) < 3 or len(body) > 1000:
        raise ValidationError("Notice text must be between 3 and 1000 characters.")
    return body


def validate_hostel_name(name: str) -> str:
    if name is None or not str(name).strip():
        raise ValidationError("Hostel name cannot be empty.")
    name = " ".join(str(name).split())
    if len(name) < 2 or len(name) > 60:
        raise ValidationError("Hostel name must be between 2 and 60 characters.")
    return name


def validate_emergency_number(number: str) -> str:
    if number is None or not str(number).strip():
        raise ValidationError("Phone number or email cannot be empty.")
    number = " ".join(str(number).split()).strip()
    if "@" in number:
        parts = number.split("@")
        if len(parts) == 2 and "." in parts[1] and len(parts[0]) >= 1 and len(parts[1]) >= 3:
            return number.lower()
        raise ValidationError("Enter a valid email address (e.g. hostel.helpdesk@gmail.com).")
    digits = [ch for ch in number if ch.isdigit()]
    if not all(ch.isascii() and (ch.isdigit() or ch in "+- ()/") for ch in number) or not 3 <= len(digits) <= 15:
        raise ValidationError("Enter a phone number with 3 to 15 digits (spaces, +, - and brackets are allowed) or a valid email address.")
    return number


def validate_contact_label(label: str, what: str = "Name") -> str:
    if label is None or not str(label).strip():
        raise ValidationError(f"{what} cannot be empty.")
    label = " ".join(str(label).split())
    if len(label) < 2 or len(label) > 60:
        raise ValidationError(f"{what} must be between 2 and 60 characters.")
    return label
