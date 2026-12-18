"""
SQLite database layer.

get_connection() returns a connection with foreign keys enabled.
initialize_database() creates all tables if they do not already exist
(idempotent — safe to call every time the app starts).
"""
import os
import sqlite3

from app.config import DATABASE_PATH


def get_connection(db_path: str = None) -> sqlite3.Connection:
    path = db_path or DATABASE_PATH
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def _convert_legacy_local_timestamps(cur) -> None:
    """Resolved/returned times used to be saved as local ISO text ('...T...'); store them in UTC like every other timestamp."""
    from app.utils.timefmt import local_iso_to_utc

    for table, key, column in (("complaints", "complaint_id", "resolved_at"), ("leaves", "leave_id", "returned_at")):
        try:
            rows = cur.execute(f"SELECT {key}, {column} FROM {table} WHERE {column} LIKE '%T%'").fetchall()
        except sqlite3.Error:
            continue
        for row in rows:
            try:
                converted = local_iso_to_utc(row[column])
            except ValueError:
                continue
            cur.execute(f"UPDATE {table} SET {column} = ? WHERE {key} = ?", (converted, row[key]))


def initialize_database(db_path: str = None) -> None:
    conn = get_connection(db_path)
    try:
        _create_schema(conn)
    finally:
        conn.close()


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            registration_number TEXT NOT NULL UNIQUE,
            contact_number TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL UNIQUE,
            room_type TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    # Allocation and complaint tables are declared now so the schema is
    # stable for the next development batch (Room Allocation module).
    cur.execute("""
        CREATE TABLE IF NOT EXISTS allocations (
            allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            allocated_at TEXT NOT NULL DEFAULT (datetime('now')),
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (student_id) REFERENCES students(student_id),
            FOREIGN KEY (room_id) REFERENCES rooms(room_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            assigned_to TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            resolved_at TEXT,
            resolution_notes TEXT,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bugs (
            bug_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            module TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            root_cause TEXT,
            corrective_action TEXT,
            test_case TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            leave_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            from_date TEXT NOT NULL,
            to_date TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'On Leave',
            returned_at TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id),
            FOREIGN KEY (room_id) REFERENCES rooms(room_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL,
            title TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'Hostel Event',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE (event_date, title)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS signup_attempts (
            registration_number TEXT PRIMARY KEY,
            failures INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT
        )
    """)

    # Migration: link a student-role account to its student record.
    existing = {row["name"] for row in cur.execute("PRAGMA table_info(users)")}
    if "student_id" not in existing:
        cur.execute("ALTER TABLE users ADD COLUMN student_id INTEGER REFERENCES students(student_id)")

    if "status" not in existing:
        cur.execute("ALTER TABLE users ADD COLUMN status TEXT NOT NULL DEFAULT 'Active'")

    if "failed_attempts" not in existing:
        cur.execute("ALTER TABLE users ADD COLUMN failed_attempts INTEGER NOT NULL DEFAULT 0")
    if "must_change_password" not in existing:
        cur.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0")
    if "locked_until" not in existing:
        cur.execute("ALTER TABLE users ADD COLUMN locked_until TEXT")

    bug_columns = {row["name"] for row in cur.execute("PRAGMA table_info(bugs)")}
    for column in ("reported_by", "fixed_by"):
        if column not in bug_columns:
            cur.execute(f"ALTER TABLE bugs ADD COLUMN {column} TEXT")

    _convert_legacy_local_timestamps(cur)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fines (
            fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Unpaid',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            paid_at TEXT,
            payment_method TEXT,
            razorpay_link_id TEXT,
            razorpay_link_url TEXT,
            razorpay_payment_id TEXT UNIQUE,
            receipt_number TEXT UNIQUE,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workers (
            worker_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            trade TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS worker_attendance (
            worker_id INTEGER NOT NULL,
            work_date TEXT NOT NULL,
            status TEXT NOT NULL,
            PRIMARY KEY (worker_id, work_date),
            FOREIGN KEY (worker_id) REFERENCES workers(worker_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS wardens (
            warden_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gender TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            hostel_name TEXT NOT NULL,
            office_hours TEXT,
            username TEXT UNIQUE,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS emergency_contacts (
            contact_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            number TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'University',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            notice_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            audience TEXT NOT NULL,
            student_id INTEGER,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_attendance (
            student_id INTEGER NOT NULL,
            att_date TEXT NOT NULL,
            status TEXT NOT NULL,
            marked_by TEXT NOT NULL,
            PRIMARY KEY (student_id, att_date),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fmea (
            fmea_id INTEGER PRIMARY KEY AUTOINCREMENT,
            process_step TEXT NOT NULL,
            failure_mode TEXT NOT NULL,
            effect TEXT NOT NULL,
            cause TEXT NOT NULL,
            severity INTEGER NOT NULL,
            occurrence INTEGER NOT NULL,
            detection INTEGER NOT NULL,
            current_controls TEXT,
            recommended_action TEXT,
            module TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sipoc (
            sipoc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier TEXT NOT NULL,
            input TEXT NOT NULL,
            process TEXT NOT NULL,
            output TEXT NOT NULL,
            customer TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS visitors (
            visitor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            visitor_name TEXT NOT NULL,
            relation TEXT NOT NULL,
            phone TEXT,
            purpose TEXT NOT NULL,
            in_time TEXT NOT NULL,
            out_time TEXT,
            logged_by TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS notice_reads (
            student_id INTEGER NOT NULL,
            notice_id INTEGER NOT NULL,
            PRIMARY KEY (student_id, notice_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS meal_menu (
            menu_date TEXT NOT NULL,
            meal TEXT NOT NULL,
            items TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            PRIMARY KEY (menu_date, meal)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS meal_feedback (
            student_id INTEGER NOT NULL,
            menu_date TEXT NOT NULL,
            meal TEXT NOT NULL,
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            comment TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (student_id, menu_date, meal),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS meal_queue (
            queue_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            queue_date TEXT NOT NULL,
            meal TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Waiting' CHECK (status IN ('Waiting', 'Served')),
            joined_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE (student_id, queue_date, meal),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS staff_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            kind TEXT NOT NULL,
            details TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Done')),
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            done_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS staff_shifts (
            shift_id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            username TEXT NOT NULL,
            started_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            ended_at TEXT,
            handover TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS gate_log (
            gate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            direction TEXT NOT NULL CHECK (direction IN ('In', 'Out')),
            logged_at TEXT NOT NULL,
            late INTEGER NOT NULL DEFAULT 0,
            logged_by TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS cleaning_checks (
            check_date TEXT NOT NULL,
            hostel TEXT NOT NULL,
            floor INTEGER NOT NULL,
            area TEXT NOT NULL,
            done_by TEXT NOT NULL,
            done_at TEXT NOT NULL,
            PRIMARY KEY (check_date, hostel, floor, area)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS discipline_cases (
            case_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL,
            action_taken TEXT,
            status TEXT NOT NULL DEFAULT 'Open',
            opened_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            closed_at TEXT,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS room_inspections (
            inspection_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            inspected_on TEXT NOT NULL,
            cleanliness INTEGER NOT NULL CHECK (cleanliness BETWEEN 1 AND 5),
            issues TEXT,
            result TEXT NOT NULL,
            inspected_by TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms(room_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS welfare_notes (
            note_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            note TEXT NOT NULL,
            follow_up_date TEXT,
            status TEXT NOT NULL DEFAULT 'Open',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fee_charges (
            charge_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            head TEXT NOT NULL,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
            due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Unpaid',
            paid_at TEXT,
            method TEXT,
            reference TEXT,
            receipt_number TEXT UNIQUE,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dues_followups (
            followup_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            note TEXT NOT NULL,
            followed_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS deposits (
            deposit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
            received_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Held',
            refunded_on TEXT,
            received_by TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS health_visits (
            visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            complaint TEXT NOT NULL,
            diagnosis TEXT NOT NULL,
            treatment TEXT NOT NULL,
            outcome TEXT NOT NULL,
            visited_at TEXT NOT NULL DEFAULT (datetime('now')),
            discharged_at TEXT,
            seen_by TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS medicine_stock (
            medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            unit TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity >= 0),
            reorder_level INTEGER NOT NULL DEFAULT 10,
            expiry_date TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS medicine_issues (
            issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL,
            medicine_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            issued_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (visit_id) REFERENCES health_visits(visit_id),
            FOREIGN KEY (medicine_id) REFERENCES medicine_stock(medicine_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS medical_certificates (
            cert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            from_date TEXT NOT NULL,
            to_date TEXT NOT NULL,
            reason TEXT NOT NULL,
            issued_by TEXT NOT NULL,
            issued_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS parcels (
            parcel_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            sender TEXT NOT NULL,
            description TEXT NOT NULL,
            received_by TEXT NOT NULL,
            received_at TEXT NOT NULL DEFAULT (datetime('now')),
            collected_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS desk_requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            kind TEXT NOT NULL,
            purpose TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','Ready','Issued','Rejected')),
            note TEXT,
            source TEXT NOT NULL DEFAULT 'Student',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            handled_by TEXT,
            handled_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS visitor_preapprovals (
            approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            visitor_name TEXT NOT NULL,
            relation TEXT NOT NULL,
            visit_date TEXT NOT NULL,
            purpose TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Expected' CHECK (status IN ('Expected','Cancelled')),
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT NOT NULL CHECK (area IN ('Parts','Supplies','Mess')),
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            quantity REAL NOT NULL DEFAULT 0 CHECK (quantity >= 0),
            reorder_level REAL NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
            UNIQUE (area, name)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_moves (
            move_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES stock_items(item_id),
            kind TEXT NOT NULL CHECK (kind IN ('In','Out')),
            quantity REAL NOT NULL CHECK (quantity > 0),
            cost_paise INTEGER NOT NULL DEFAULT 0 CHECK (cost_paise >= 0),
            note TEXT,
            moved_by TEXT NOT NULL,
            moved_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS work_orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            title TEXT NOT NULL,
            priority TEXT NOT NULL CHECK (priority IN ('Low','Medium','High','Urgent')),
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','In Progress','Done')),
            part_id INTEGER REFERENCES stock_items(item_id),
            part_qty REAL NOT NULL DEFAULT 0,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            done_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS patrol_rounds (
            round_id INTEGER PRIMARY KEY AUTOINCREMENT,
            checkpoint TEXT NOT NULL,
            result TEXT NOT NULL CHECK (result IN ('All clear','Issue found')),
            note TEXT,
            done_by TEXT NOT NULL,
            done_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            severity TEXT NOT NULL CHECK (severity IN ('Minor','Serious','Critical')),
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Resolved')),
            action_taken TEXT,
            reported_by TEXT NOT NULL,
            reported_at TEXT NOT NULL DEFAULT (datetime('now')),
            resolved_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS room_change_requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            from_room_id INTEGER NOT NULL REFERENCES rooms(room_id),
            to_room_id INTEGER REFERENCES rooms(room_id),
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','Approved','Rejected','Withdrawn')),
            note TEXT,
            decided_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            decided_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lost_found (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK (kind IN ('Lost','Found')),
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            student_id INTEGER REFERENCES students(student_id),
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Returned','Closed')),
            handled_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            closed_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS laundry_orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            items INTEGER NOT NULL CHECK (items BETWEEN 1 AND 30),
            status TEXT NOT NULL DEFAULT 'Received' CHECK (status IN ('Received','Washing','Ready','Collected')),
            received_by TEXT NOT NULL,
            received_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS guardians (
            student_id INTEGER PRIMARY KEY REFERENCES students(student_id),
            name TEXT NOT NULL,
            relation TEXT NOT NULL,
            phone TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS outings (
            outing_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            destination TEXT NOT NULL,
            purpose TEXT NOT NULL,
            out_at TEXT NOT NULL,
            return_by TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending','Approved','Denied','Cancelled','Out','Returned')),
            guardian_name TEXT,
            guardian_phone TEXT,
            permission_mode TEXT,
            permission_note TEXT,
            decided_by TEXT,
            decided_at TEXT,
            pass_number TEXT UNIQUE,
            pass_code TEXT,
            left_at TEXT,
            returned_at TEXT,
            late INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS renewal_rounds (
            round_id INTEGER PRIMARY KEY AUTOINCREMENT,
            term TEXT NOT NULL,
            deadline TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Closed')),
            opened_by TEXT NOT NULL,
            opened_at TEXT NOT NULL DEFAULT (datetime('now')),
            closed_at TEXT,
            released_count INTEGER NOT NULL DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS renewal_responses (
            round_id INTEGER NOT NULL REFERENCES renewal_rounds(round_id),
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            choice TEXT NOT NULL CHECK (choice IN ('Keep','Release')),
            responded_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (round_id, student_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS meal_optouts (
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            meal_date TEXT NOT NULL,
            meal TEXT NOT NULL CHECK (meal IN ('Breakfast','Lunch','Snacks','Dinner')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (student_id, meal_date, meal)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS roommate_concerns (
            concern_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            room_id INTEGER NOT NULL REFERENCES rooms(room_id),
            topic TEXT NOT NULL,
            details TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Acknowledged','Resolved','Withdrawn')),
            warden_note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            decided_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS checkouts (
            checkout_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            vacate_on TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Requested' CHECK (status IN ('Requested','Completed','Cancelled','Declined')),
            dues_cleared_by TEXT,
            dues_cleared_at TEXT,
            room_note TEXT,
            decided_by TEXT,
            decided_at TEXT,
            requested_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS emergency_sos (
            sos_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            room_number TEXT NOT NULL,
            kind TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open','Acknowledged','Responding','Resolved')),
            response_note TEXT NOT NULL DEFAULT '',
            handled_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            sender_role TEXT NOT NULL CHECK(sender_role IN ('Parent','Warden','Administrator','Super Admin')),
            sender_name TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_id_cards (
            student_id INTEGER PRIMARY KEY REFERENCES students(student_id),
            token TEXT NOT NULL UNIQUE,
            issued_at TEXT NOT NULL DEFAULT (datetime('now')),
            revoked INTEGER NOT NULL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS escalations (
            escalation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            case_id INTEGER,
            raised_by TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Approved','Rejected','Returned')),
            decision_note TEXT,
            decided_by TEXT,
            decided_at TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS counselling_sessions (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            topic TEXT NOT NULL,
            message TEXT NOT NULL,
            source TEXT NOT NULL CHECK (source IN ('Student','Warden')),
            status TEXT NOT NULL DEFAULT 'Requested' CHECK (status IN ('Requested','Scheduled','Completed','Declined','Cancelled')),
            scheduled_at TEXT,
            session_note TEXT,
            handled_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            completed_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu_polls (
            poll_id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            meal TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Closed')),
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            closed_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu_poll_options (
            option_id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL REFERENCES menu_polls(poll_id),
            label TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu_poll_votes (
            poll_id INTEGER NOT NULL REFERENCES menu_polls(poll_id),
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            option_id INTEGER NOT NULL REFERENCES menu_poll_options(option_id),
            PRIMARY KEY (poll_id, student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS committee_meetings (
            meeting_id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_on TEXT NOT NULL,
            agenda TEXT NOT NULL,
            minutes TEXT,
            status TEXT NOT NULL DEFAULT 'Scheduled' CHECK (status IN ('Scheduled','Held','Cancelled')),
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_findings (
            finding_id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT NOT NULL CHECK (area IN ('Finance','Stock','Records','Other')),
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            severity TEXT NOT NULL CHECK (severity IN ('Low','Medium','High')),
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Closed')),
            raised_by TEXT NOT NULL,
            closing_note TEXT,
            closed_at TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS guest_rooms (
            guest_room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL UNIQUE,
            beds INTEGER NOT NULL CHECK (beds BETWEEN 1 AND 6)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS guest_profiles (
            username TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            batch_year INTEGER NOT NULL,
            organisation TEXT,
            phone TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS guest_stays (
            stay_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            arrive_on TEXT NOT NULL,
            nights INTEGER NOT NULL CHECK (nights BETWEEN 1 AND 7),
            guests INTEGER NOT NULL CHECK (guests BETWEEN 1 AND 4),
            purpose TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Requested'
                CHECK (status IN ('Requested','Approved','Declined','Cancelled','Checked In','Checked Out')),
            guest_room_id INTEGER REFERENCES guest_rooms(guest_room_id),
            note TEXT,
            decided_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS inspection_visits (
            visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK (kind IN ('Fire','Health','University')),
            inspector TEXT NOT NULL,
            visited_on TEXT NOT NULL,
            summary TEXT NOT NULL,
            result TEXT NOT NULL CHECK (result IN ('Pass','Conditional','Fail')),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS inspection_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL REFERENCES inspection_visits(visit_id),
            item TEXT NOT NULL,
            outcome TEXT NOT NULL CHECK (outcome IN ('Pass','Fail','NA')),
            remark TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS corrective_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL REFERENCES inspection_visits(visit_id),
            description TEXT NOT NULL,
            due_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Done','Verified','Reopened')),
            warden_note TEXT,
            done_at TEXT,
            verify_note TEXT,
            verified_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    for table, column, ddl in (
        ("students", "gender", "TEXT"),
        ("rooms", "floor", "INTEGER NOT NULL DEFAULT 0"),
        ("rooms", "hostel_type", "TEXT"),
        ("leaves", "decided_by", "TEXT"),
        ("leaves", "decided_at", "TEXT"),
        ("leaves", "decision_note", "TEXT"),
        ("work_orders", "complaint_id", "INTEGER"),
        ("visitor_preapprovals", "visitor_id", "INTEGER"),
        ("outings", "qr_token", "TEXT"),
    ):
        existing = {row[1] for row in cur.execute(f"PRAGMA table_info({table})")}
        if column not in existing:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

    for index_sql in (
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_one_active_room_per_student "
        "ON allocations(student_id) WHERE status = 'Active'",
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_registration_number_nocase "
        "ON students(UPPER(registration_number))",
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_one_open_leave_per_student "
        "ON leaves(student_id) WHERE status = 'On Leave'",
    ):
        try:
            cur.execute(index_sql)
        except sqlite3.Error:
            pass

    cur.execute("UPDATE users SET role = 'Head Warden' WHERE role = 'Dean'")

    conn.commit()
