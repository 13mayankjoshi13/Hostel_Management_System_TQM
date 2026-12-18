"""Demo data for the newer features, tied to the demo accounts (student, parent, warden, ...). Safe to re-run."""
import sqlite3
from datetime import date, datetime, timedelta

from app.database import db as db_module
from app.services import inspector_service


def _first(cur, sql, params=()):
    rows = cur.execute(sql, params).fetchall()
    return rows[0][0] if rows else None


INSPECTION_ITEMS = inspector_service.CHECKLISTS
ROOMMATES = ("Harshit Joshi", "Karan Das", "Rahul Mehra", "Rohan Gupta", "Sagar Joshi", "Tanmay Pandey")


def _add_roommates(cur, demo, count):
    """A small boys' block so the demo has roommates, a queue, dues and so on, even on a fresh database."""
    room_id = _first(cur, "SELECT room_id FROM allocations WHERE student_id = ? AND status = 'Active'", (demo,))
    for i, name in enumerate(ROOMMATES[:count]):
        reg = f"24103020{40 + i}"
        if _first(cur, "SELECT 1 FROM students WHERE registration_number = ?", (reg,)):
            continue
        cur.execute("INSERT INTO students (name, registration_number, contact_number, gender) VALUES (?,?,?, 'Male')",
                    (name, reg, f"98765433{i:02d}"))
        sid = cur.lastrowid
        share = i == 0 and room_id and _first(
            cur, "SELECT 1 FROM rooms r WHERE r.room_id = ? AND r.capacity > (SELECT COUNT(*) FROM allocations a WHERE a.room_id = r.room_id AND a.status = 'Active')", (room_id,))
        if share:
            rid = room_id
        else:
            cur.execute("INSERT INTO rooms (room_number, room_type, capacity, floor, hostel_type) VALUES (?, 'Single', 1, 1, 'Boys')", (f"D1{i:02d}",))
            rid = cur.lastrowid
        cur.execute("INSERT INTO allocations (student_id, room_id, status) VALUES (?,?, 'Active')", (sid, rid))


def _seed_bugs():
    from app.database import log_bugs
    from app.services import bug_service
    from app.utils import session

    session.set_session("hostel_admin", "Administrator")
    try:
        log_bugs.run()
        titles = {b["title"] for b in bug_service.get_all_bugs()}
        extra = [
            ("UI", "UI/UX", "Parent portal shows no hint when no messages exist yet",
             "A parent opening Messages for the first time sees an empty box with no guidance.", "Low", "Low", "close"),
            ("Other", "Functional", "Outing pass QR image needs the optional qrcode package",
             "Without the package the printed pass shows only the token text.", "Medium", "Medium", "open"),
            ("Other", "Validation", "Scanner input with trailing spaces fails the pass check",
             "Keyboard-wedge scanners add a trailing space or newline, so a valid token is reported as not found.", "High", "High", "progress"),
        ]
        for module, category, title, desc, sev, prio, end in extra:
            if title in titles:
                continue
            bid = bug_service.log_bug(module, category, title, desc, sev, prio, reported_by="Mayank")
            if end in ("close", "progress"):
                bug_service.start_progress(bid)
            if end == "close":
                bug_service.mark_fixed(bid, "No empty-state text was written.", "Added a short empty-state message.",
                                       "tests/test_batch111.py", fixed_by="Mayank")
                bug_service.close_bug(bid)
    finally:
        session.clear_session()


def seed_extra(db_path=None):
    conn = sqlite3.connect(db_path or db_module.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        demo = _first(cur, "SELECT student_id FROM users WHERE username = 'student'")
        if not demo:
            return
        room = cur.execute("SELECT a.room_id, r.room_number FROM allocations a JOIN rooms r ON r.room_id = a.room_id "
                           "WHERE a.student_id = ? AND a.status = 'Active'", (demo,)).fetchone()
        existing = _first(cur, "SELECT COUNT(*) FROM allocations WHERE status = 'Active' AND student_id != ?", (demo,)) or 0
        if existing < 6:
            _add_roommates(cur, demo, 6 - existing)
            conn.commit()
        others = [r[0] for r in cur.execute("SELECT student_id FROM allocations WHERE status = 'Active' AND student_id != ? "
                                            "ORDER BY student_id LIMIT 6", (demo,))]
        now = datetime.now()
        today = date.today()
        stamp = lambda days=0, hours=0: (now + timedelta(days=days, hours=hours)).strftime("%Y-%m-%d %H:%M")
        ts = lambda days=0, hours=0: (now + timedelta(days=days, hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
        d = lambda days=0: (today + timedelta(days=days)).isoformat()

        if not _first(cur, "SELECT 1 FROM parent_messages WHERE student_id = ?", (demo,)):
            for days, role, who, body in (
                (-3, "Parent", "parent", "Good evening. Mayank mentioned a tap leaking in his room. Has it been looked at?"),
                (-3, "Warden", "warden", "Good evening. Yes, it is with maintenance and a work order is open. It should be fixed this week."),
                (-1, "Parent", "parent", "Thank you. He plans to come home on Saturday. Please approve his outing once I confirm on the phone."),
                (-1, "Warden", "warden", "Noted. I will call you on the number on file before approving the outing pass."),
            ):
                cur.execute("INSERT INTO parent_messages (student_id, sender_role, sender_name, body, created_at) VALUES (?,?,?,?,?)",
                            (demo, role, who, body, ts(days)))

        if not _first(cur, "SELECT 1 FROM inspection_visits"):
            for kind, days, summary, result, fails in (
                ("Fire", -12, "Annual fire safety inspection of all blocks.", "Conditional", (("Emergency exits unblocked", "Bicycles stacked at the Block B ground-floor exit."),)),
                ("Health", -20, "Quarterly mess and water inspection.", "Pass", ()),
                ("University", -5, "Records and registers review by the university office.", "Conditional",
                 (("Visitor register maintained", "Three entries missing exit times."), ("Anti-ragging notices displayed", "Notice missing on the second floor."))),
            ):
                cur.execute("INSERT INTO inspection_visits (kind, inspector, visited_on, summary, result) VALUES (?,?,?,?,?)", ("%s" % kind, "inspector", d(days), summary, result))
                vid = cur.lastrowid
                failed = dict(fails)
                for item in INSPECTION_ITEMS[kind]:
                    cur.execute("INSERT INTO inspection_items (visit_id, item, outcome, remark) VALUES (?,?,?,?)",
                                (vid, item, "Fail" if item in failed else "Pass", failed.get(item)))
                    if item in failed:
                        cur.execute("INSERT INTO corrective_actions (visit_id, description, due_on, status, warden_note, done_at) VALUES (?,?,?,?,?,?)",
                                    (vid, f"{item}: {failed[item]}", d(days + 14), "Done" if kind == "Fire" else "Open",
                                     "Cleared the exit and put up a no-parking sign." if kind == "Fire" else None, ts(days + 6) if kind == "Fire" else None))

        if not _first(cur, "SELECT 1 FROM guest_rooms"):
            for label, beds in (("G1", 2), ("G2", 2), ("G3", 4)):
                cur.execute("INSERT INTO guest_rooms (label, beds) VALUES (?, ?)", (label, beds))
            cur.execute("INSERT OR IGNORE INTO guest_profiles (username, full_name, batch_year, organisation, phone) VALUES (?,?,?,?,?)",
                        ("alumni", "Rohit Sharma", 2019, "Infosys, Pune", "9876500011"))
            g1 = _first(cur, "SELECT guest_room_id FROM guest_rooms WHERE label = 'G1'")
            for arrive, nights, guests, purpose, status, g_room, note in (
                (d(-20), 2, 1, "Attending the annual alumni meet", "Checked Out", g1, None),
                (d(6), 2, 2, "Campus visit with family before relocation", "Approved", g1, None),
                (d(20), 3, 1, "Guest lecture for juniors and a night stay", "Requested", None, None),
                (d(-40), 1, 1, "Short visit", "Declined", None, "Guest rooms were full for that weekend."),
            ):
                cur.execute("INSERT INTO guest_stays (username, arrive_on, nights, guests, purpose, status, guest_room_id, note, decided_by) "
                            "VALUES (?,?,?,?,?,?,?,?,?)", ("alumni", arrive, nights, guests, purpose, status, g_room, note, "warden" if status != "Requested" else None))

        if not _first(cur, "SELECT 1 FROM audit_findings"):
            for area, title, details, sev, status, note, days in (
                ("Finance", "Fee marked paid without receipt", "Fee 14 (Hostel fee) is marked paid with no receipt number.", "High", "Open", None, -3),
                ("Stock", "Mess stock received without cost", "Rice received on the 5th has no cost recorded.", "Medium", "Open", None, -5),
                ("Finance", "Late fines not followed up", "Three fines unpaid for over 30 days.", "Medium", "Closed", "Accountant sent reminders; two paid, one waived by the Head Warden.", -12),
                ("Records", "Missing contact numbers", "Two residents have no contact number on file.", "Low", "Closed", "Numbers updated by the Warden.", -15),
            ):
                cur.execute("INSERT INTO audit_findings (area, title, details, severity, status, raised_by, closing_note, closed_at, created_at) "
                            "VALUES (?,?,?,?,?,?,?,?,?)", (area, title, details, sev, status, "auditor", note, ts(days + 2) if note else None, ts(days)))

        if not _first(cur, "SELECT 1 FROM menu_polls"):
            for q, meal, status, opts, days in (
                ("Which dish should replace Sunday dinner?", "Dinner", "Open", ("Paneer butter masala", "Veg biryani", "Chole bhature"), -1),
                ("Better Sunday breakfast?", "Breakfast", "Closed", ("Poha", "Aloo paratha"), -8),
            ):
                cur.execute("INSERT INTO menu_polls (question, meal, status, created_by, created_at) VALUES (?,?,?,?,?)",
                            (q, meal, status, "mess_committee", ts(days)))
                pid = cur.lastrowid
                oids = []
                for o in opts:
                    cur.execute("INSERT INTO menu_poll_options (poll_id, label) VALUES (?,?)", (pid, o))
                    oids.append(cur.lastrowid)
                for i, sid_ in enumerate(others):
                    cur.execute("INSERT OR IGNORE INTO menu_poll_votes (poll_id, student_id, option_id) VALUES (?,?,?)", (pid, sid_, oids[i % len(oids)]))
            cur.execute("INSERT INTO committee_meetings (meeting_on, agenda, minutes, status, created_by) VALUES (?,?,?,?,?)",
                        (d(-10), "Review last month's feedback", "Agreed to ask the mess for fresher vegetables and less oil. Poll on Sunday dishes to follow.", "Held", "mess_committee"))
            cur.execute("INSERT INTO committee_meetings (meeting_on, agenda, status, created_by) VALUES (?,?,?,?)",
                        (d(5), "Discuss Sunday menu poll results and festival special meal", "Scheduled", "mess_committee"))
            for days, meal, rating, text in ((-1, "Dinner", 2, "Dal was watery and rotis were cold."), (-2, "Lunch", 4, "Rajma was good this week."),
                                             (-3, "Breakfast", 1, "Breakfast ran out before 8:30."), (-2, "Snacks", 3, "Tea was fine but samosas were oily.")):
                for sid_ in others[:1]:
                    cur.execute("INSERT OR IGNORE INTO meal_feedback (student_id, menu_date, meal, rating, comment) VALUES (?,?,?,?,?)",
                                (sid_, d(days), meal, rating, text))

        if not _first(cur, "SELECT 1 FROM counselling_sessions"):
            for who, days, topic, msg, src, status, when, note in (
                (demo, -1, "Studies", "Finding it hard to keep up with the semester workload.", "Student", "Requested", None, None),
                (others[0], -6, "Homesickness", "Feeling low since joining the hostel.", "Student", "Completed", ts(-4), "Discussed routine and peer support; follow up in a month."),
                (others[1], -3, "Other", "Warden noticed the student skipping meals and staying in the room.", "Warden", "Scheduled", ts(2), None),
                (others[2], -9, "Stress or anxiety", "Exam stress.", "Student", "Completed", ts(-7), "Shared study-planning and breathing techniques."),
                (others[3], -5, "Roommate or social", "Disagreements with a roommate.", "Student", "Completed", ts(-3), "Agreed a shared timetable; Warden informed only that a session happened."),
            ):
                cur.execute("INSERT INTO counselling_sessions (student_id, topic, message, source, status, scheduled_at, session_note, handled_by, created_at) "
                            "VALUES (?,?,?,?,?,?,?,?,?)",
                            (who, topic, msg, src, status, when[:16] if when else None, note, "counsellor" if status != "Requested" else None, ts(days)))

        if not _first(cur, "SELECT 1 FROM escalations"):
            for days, kind, title, details, status, note in (
                (-4, "Fine waiver", "Waive late-return fine", "Student returned 40 minutes late due to a bus breakdown; the Warden recommends waiving the fine.", "Approved", "Approved. Keep the bus delay proof on file."),
                (-2, "Policy exception", "Extra visitor hours for exam week", "Parents of final-year students request visits until 8 pm during exams.", "Open", None),
                (-1, "Discipline case", "Repeated quiet-hours violation", "Third quiet-hours complaint against the same room in a month.", "Open", None),
            ):
                cur.execute("INSERT INTO escalations (kind, title, details, raised_by, status, decision_note, decided_by, decided_at, created_at) "
                            "VALUES (?,?,?,?,?,?,?,?,?)",
                            (kind, title, details, "warden", status, note, "head_warden" if note else None, ts(days + 1) if note else None, ts(days)))

        if not _first(cur, "SELECT 1 FROM outings WHERE student_id = ?", (demo,)):
            g = cur.execute("SELECT name, phone FROM guardians WHERE student_id = ?", (demo,)).fetchone()
            gname, gphone = (g["name"], g["phone"]) if g else ("Demo Parent", "9876500000")
            year = today.year
            cur.execute("INSERT INTO outings (student_id, destination, purpose, out_at, return_by, status, guardian_name, guardian_phone, "
                        "permission_mode, permission_note, decided_by, decided_at, pass_number, pass_code, qr_token, left_at, returned_at, late) "
                        "VALUES (?,?,?,?,?, 'Returned', ?,?, 'Phone call', 'Spoke to father', 'warden', ?, ?, '482913', 'demo-qr-returned', ?, ?, 0)",
                        (demo, "City Library", "Study material", stamp(-6, -4), stamp(-6, 2), gname, gphone, ts(-7),
                         f"OUT-{year}-90001", stamp(-6, -4), stamp(-6, 1)))
            cur.execute("INSERT INTO outings (student_id, destination, purpose, out_at, return_by, status, guardian_name, guardian_phone, "
                        "permission_mode, permission_note, decided_by, decided_at, pass_number, pass_code, qr_token) "
                        "VALUES (?,?,?,?,?, 'Approved', ?,?, 'Phone call', 'Parent confirmed on call', 'warden', ?, ?, '730154', 'demo-qr-approved')",
                        (demo, "Home (Dehradun)", "Weekend family visit", stamp(1, 0), stamp(1, 8), gname, gphone, ts(-1), f"OUT-{year}-90002"))
            if others:
                cur.execute("INSERT INTO outings (student_id, destination, purpose, out_at, return_by, status, guardian_name, guardian_phone) "
                            "VALUES (?,?,?,?,?, 'Pending', 'Guardian', '9876500001')",
                            (others[0], "Market", "Buy stationery", stamp(1, 2), stamp(1, 6)))

        if not _first(cur, "SELECT 1 FROM emergency_sos WHERE student_id = ?", (demo,)):
            cur.execute("INSERT INTO emergency_sos (student_id, room_number, kind, details, status, response_note, handled_by, created_at, updated_at) "
                        "VALUES (?,?, 'Medical', 'Severe headache and dizziness', 'Resolved', 'Taken to the sick room, rested, fine now.', 'warden', ?, ?)",
                        (demo, room["room_number"] if room else "A201", ts(-9), ts(-9, 1)))
            if len(others) > 1:
                r2 = _first(cur, "SELECT r.room_number FROM allocations a JOIN rooms r ON r.room_id = a.room_id WHERE a.student_id = ? AND a.status = 'Active'", (others[1],))
                cur.execute("INSERT INTO emergency_sos (student_id, room_number, kind, details, status, created_at, updated_at) "
                            "VALUES (?,?, 'Security', 'Unknown person near the back stairs', 'Open', ?, ?)", (others[1], r2 or "-", ts(0, -1), ts(0, -1)))
                cur.execute("INSERT INTO emergency_sos (student_id, room_number, kind, details, status, response_note, handled_by, created_at, updated_at) "
                            "VALUES (?,?, 'Fire', 'Smell of burning from the extension board', 'Responding', 'Security checking the floor.', 'security_staff', ?, ?)",
                            (others[2] if len(others) > 2 else others[1], r2 or "-", ts(0, -2), ts(0, -2)))

        if room and not _first(cur, "SELECT 1 FROM roommate_concerns WHERE student_id = ?", (demo,)):
            cur.execute("INSERT INTO roommate_concerns (student_id, room_id, topic, details, status, warden_note, created_at, decided_at) "
                        "VALUES (?,?, 'Noise', 'Music continues after 11 pm on weekdays and affects study.', 'Acknowledged', 'Spoke to the room. Will recheck next week.', ?, ?)",
                        (demo, room["room_id"], ts(-4), ts(-3)))

        if not _first(cur, "SELECT 1 FROM renewal_rounds"):
            cur.execute("INSERT INTO renewal_rounds (term, deadline, status, opened_by) VALUES ('Spring 2027', ?, 'Open', 'hostel_admin')", (d(14),))
            rid = cur.lastrowid
            for i, sid in enumerate(others[:4]):
                cur.execute("INSERT INTO renewal_responses (round_id, student_id, choice) VALUES (?,?,?)", (rid, sid, "Release" if i == 3 else "Keep"))

        if _first(cur, "SELECT COUNT(*) FROM lost_found") < 6:
            found = (("Grey hoodie with a college logo", "Common room", 'Open', 0, None), ("Casio scientific calculator", "Study hall", 'Open', 1, None),
                     ("Boat earphones, black", "Mess hall", 'Open', 2, None), ("Steel lunch box", "Corridor, floor 1", 'Open', 3, None),
                     ("Room key with red tag", "Gate", 'Open', 5, None))
            for desc, place, status, age, _ in found:
                cur.execute("INSERT INTO lost_found (kind, description, location, status, handled_by, created_at) VALUES ('Found', ?,?,?, 'security_staff', ?)",
                            (desc, place, status, ts(-age)))
            cur.execute("INSERT INTO lost_found (kind, description, location, student_id, status, created_at) VALUES ('Lost', 'Black earbuds case', 'Study hall', ?, 'Open', ?)", (demo, ts(-1)))
            cur.execute("INSERT INTO lost_found (kind, description, location, student_id, status, handled_by, created_at) VALUES ('Lost', 'Notebook, green cover', 'Library', ?, 'Closed', 'security_staff', ?)", (demo, ts(-12)))
            if others:
                cur.execute("INSERT INTO lost_found (kind, description, location, student_id, status, handled_by, created_at) VALUES ('Found', 'Umbrella, blue', 'Gate', ?, 'Returned', 'security_staff', ?)", (others[0], ts(-8)))

        if len(others) > 4 and not _first(cur, "SELECT 1 FROM checkouts"):
            cur.execute("INSERT INTO checkouts (student_id, vacate_on, reason, dues_cleared_by, dues_cleared_at) VALUES (?,?, 'Course finished, moving out', 'accountant', ?)",
                        (others[4], d(3), ts(-1)))
            if len(others) > 5:
                cur.execute("INSERT INTO checkouts (student_id, vacate_on, reason) VALUES (?,?, 'Shifting to a rented flat')", (others[5], d(10)))

        if not _first(cur, "SELECT 1 FROM meal_optouts"):
            for sid, days, meal in ((demo, 1, "Lunch"), (demo, 2, "Dinner")) + tuple((o, 1, "Dinner") for o in others[:3]):
                cur.execute("INSERT OR IGNORE INTO meal_optouts (student_id, meal_date, meal) VALUES (?,?,?)", (sid, d(days), meal))
        if not _first(cur, "SELECT 1 FROM meal_feedback WHERE student_id = ?", (demo,)):
            for days, meal, rating, text in ((-1, "Dinner", 4, "Dal was good"), (-1, "Lunch", 3, "Rice undercooked"), (-2, "Breakfast", 5, "Poha was great")):
                cur.execute("INSERT OR IGNORE INTO meal_feedback (student_id, menu_date, meal, rating, comment) VALUES (?,?,?,?,?)", (demo, d(days), meal, rating, text))

        if not _first(cur, "SELECT 1 FROM complaints WHERE description LIKE 'Tap is leaking%'"):
            cur.execute("INSERT INTO complaints (student_id, category, description, status, assigned_to, created_at) VALUES (?, 'Maintenance', "
                        "'Tap is leaking in the room washbasin', 'Assigned', 'maintenance_staff', ?)", (demo, ts(-3)))
            cid = cur.lastrowid
            cur.execute("INSERT INTO work_orders (location, title, priority, status, created_by, complaint_id, created_at) VALUES (?, 'Fix leaking tap', 'Medium', 'In Progress', 'maintenance_staff', ?, ?)",
                        (f"Room {room['room_number']}" if room else "Block A", cid, ts(-2)))

        if not _first(cur, "SELECT 1 FROM deposits WHERE student_id = ?", (demo,)):
            cur.execute("INSERT INTO deposits (student_id, amount_paise, received_on, status, received_by) VALUES (?, 500000, ?, 'Held', 'accountant')", (demo, d(-120)))

        visit = _first(cur, "SELECT visit_id FROM health_visits WHERE student_id = ? ORDER BY visit_id LIMIT 1", (demo,))
        med = _first(cur, "SELECT medicine_id FROM medicine_stock ORDER BY medicine_id LIMIT 1")
        if visit and med and not _first(cur, "SELECT 1 FROM medicine_issues WHERE visit_id = ?", (visit,)):
            cur.execute("INSERT INTO medicine_issues (visit_id, medicine_id, quantity) VALUES (?,?,2)", (visit, med))

        if not _first(cur, "SELECT 1 FROM cleaning_checks WHERE check_date = ?", (d(),)):
            for area in ("Corridor", "Washroom"):
                cur.execute("INSERT OR IGNORE INTO cleaning_checks (check_date, hostel, floor, area, done_by, done_at) VALUES (?, 'Boys', 1, ?, 'housekeeping_staff', ?)", (d(), area, ts()))

        if others and not _first(cur, "SELECT 1 FROM room_change_requests"):
            fr = _first(cur, "SELECT room_id FROM allocations WHERE student_id = ? AND status = 'Active'", (others[0],))
            if fr:
                cur.execute("INSERT INTO room_change_requests (student_id, from_room_id, reason) VALUES (?,?, 'Need a ground-floor room for a knee injury')", (others[0], fr))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    _seed_bugs()
