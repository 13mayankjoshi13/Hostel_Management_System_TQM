"""Batch 99: night roll call and the Parent portal."""
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        self._orig = (config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV)
        config.DATABASE_PATH = db_module.DATABASE_PATH = os.path.join(self.tmp, "t.db")
        ls.ERROR_LOG_CSV = os.path.join(self.tmp, "e.csv")
        ls.AUDIT_LOG_CSV = os.path.join(self.tmp, "a.csv")
        db_module.initialize_database(config.DATABASE_PATH)
        from app.utils import session
        from app.services import allocation_service, room_service, student_service
        session.set_session("admin", "Administrator")
        room = room_service.add_room("B101", "Double", 2, 1, "Boys")
        self.s1 = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.s2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        self.s3 = student_service.add_student("Kabir Shah", "AB1003", "9876543203", "Male")
        for s in (self.s1, self.s2):
            allocation_service.allocate_room(s, room)

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _as(self, role, sid=None):
        from app.utils import session
        session.set_session("u", role, sid)


class TestNightRoll(Base):
    def test_away_students_are_left_for_the_warden(self):
        from app.services import attendance_service as a, gate_service
        from app.database.db import get_connection
        self._as("Security Staff")
        gate_service.log_movement(self.s2, "Out")
        self._as("Warden")
        roster = {r["student_id"]: r for r in a.get_roster(date.today().isoformat())}
        self.assertEqual(roster[self.s2]["note"], "Gate log says out, no pass")
        self.assertEqual(roster[self.s1]["note"], "")
        self.assertEqual(a.night_summary(), {"unmarked": 1, "on_pass": 0, "overdue": 0, "no_pass": 1})
        self.assertEqual(a.mark_all_present(), {"marked": 1, "left_for_warden": 1})
        roster = {r["student_id"]: r for r in a.get_roster(date.today().isoformat())}
        self.assertEqual((roster[self.s1]["status"], roster[self.s2]["status"]), ("Present", "Unmarked"))
        self.assertEqual(a.mark_all_present(), {"marked": 0, "left_for_warden": 1})

    def test_pass_notes_and_overdue(self):
        from app.services import attendance_service as a
        from app.database.db import get_connection
        now = datetime.now()
        conn = get_connection()
        conn.execute("INSERT INTO outings (student_id, destination, purpose, out_at, return_by, status, pass_number, pass_code) "
                     "VALUES (?, 'Mall', 'Shopping', ?, ?, 'Out', 'OUT-1', '123456')",
                     (self.s1, (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"), (now + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        self._as("Warden")
        self.assertTrue(a.get_roster(date.today().isoformat())[0]["note"].startswith("Out on pass OUT-1"))
        self.assertEqual(a.night_summary()["on_pass"], 1)
        conn.execute("UPDATE outings SET return_by = ?", ((now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M"),))
        conn.commit()
        conn.close()
        self.assertEqual(a.night_summary()["overdue"], 1)

    def test_past_days_have_no_notes_and_other_roles_refused(self):
        from app.services import attendance_service as a
        from app.utils.validation import ValidationError
        self._as("Warden")
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.assertTrue(all(r["note"] == "" for r in a.get_roster(yesterday)))
        for role in ("Staff", "Accountant", "Security Staff", "Student"):
            self._as(role)
            with self.assertRaises(ValidationError):
                a.mark_all_present()
            with self.assertRaises(ValidationError):
                a.night_summary()


class TestParentPortal(Base):
    def _parent(self, sid):
        from app.services import auth_service
        self._as("Super Admin")
        return auth_service.create_user(f"parent{sid}", "Parent@123", "Parent", sid)

    def test_parent_accounts(self):
        from app.services import auth_service
        from app.utils.validation import ValidationError
        self._as("Super Admin")
        with self.assertRaises(ValidationError):
            auth_service.create_user("noparent", "Parent@123", "Parent")
        auth_service.create_user("student1", "Student@123", "Student", self.s1)
        auth_service.create_user("father1", "Parent@123", "Parent", self.s1)
        auth_service.create_user("mother1", "Parent@123", "Parent", self.s1)
        with self.assertRaises(ValidationError):
            auth_service.create_user("uncle1", "Parent@123", "Parent", self.s1)
        with self.assertRaises(ValidationError):
            auth_service.create_user("student1b", "Student@123", "Student", self.s1)
        with self.assertRaises(ValidationError):
            auth_service.create_user("warden9", "Warden@123", "Warden", self.s1)
        self.assertIn("Parent", auth_service.LOGIN_PANELS["Parent"])
        user = auth_service.authenticate("father1", "Parent@123", "Parent")
        self.assertEqual((user["role"], user["student_id"]), ("Parent", self.s1))
        with self.assertRaises(ValidationError):
            auth_service.authenticate("father1", "Parent@123", "Student")

    def test_parent_sees_only_own_child(self):
        from app.services import finance_service as f, parent_service as p, outing_service, student_portal_service
        from app.utils.validation import ValidationError
        self._as("Accountant")
        f.raise_charge(self.s1, "Hostel rent", 5000, (date.today() - timedelta(days=1)).isoformat())
        f.raise_charge(self.s2, "Mess fee", 3000, (date.today() + timedelta(days=5)).isoformat())
        self._as("Warden")
        from app.services import attendance_service
        attendance_service.mark_attendance(self.s1, date.today().isoformat(), "Present")
        outing_service.set_guardian(self.s1, "Rakesh Rao", "Father", "9876543210")
        self._as("Parent", self.s1)
        o = p.overview()
        self.assertEqual((o["student"]["name"], o["room"]["room_number"], o["tonight"]), ("Arjun Rao", "B101", "Present"))
        self.assertEqual((o["fees_due_paise"], o["guardian"]["name"]), (500000, "Rakesh Rao"))
        data = p.fees()
        self.assertEqual([(c["head"], c["overdue"]) for c in data["charges"]], [("Hostel rent", 1)])
        self.assertEqual(sorted(p.activity()), ["attendance", "certificates", "complaints", "discipline", "gate", "health", "leaves", "outings"])
        self.assertEqual(sorted(p.notices_and_events()), ["events", "notices", "parcels"])
        with self.assertRaises(ValidationError):
            student_portal_service.my_fees()
        self._as("Student", self.s1)
        with self.assertRaises(ValidationError):
            p.overview()
        for role in ("Warden", "Administrator", "Staff"):
            self._as(role)
            with self.assertRaises(ValidationError):
                p.fees()

    def test_parent_cannot_act(self):
        from app.services import frontdesk_service, roomchange_service, outing_service, leave_service
        from app.utils.validation import ValidationError
        self._as("Parent", self.s1)
        for call in (lambda: frontdesk_service.raise_request(frontdesk_service.KINDS[0], "Bank account", self.s1),
                     lambda: roomchange_service.request_change("Want a quieter room please"),
                     lambda: outing_service.request_outing("Mall", "Shopping", "2030-01-01 17:00", "2030-01-01 19:00"),
                     lambda: leave_service.record_leave(self.s1, "2030-01-01", "2030-01-02", "Family function")):
            with self.assertRaises(ValidationError):
                call()

    def test_screens_have_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS, _home_screen
        for key in ("ParentHome", "ParentFees", "ParentActivity", "ParentNotices"):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], ["Parent"])
        self.assertEqual(_home_screen("Parent"), "ParentHome")


if __name__ == "__main__":
    unittest.main()
