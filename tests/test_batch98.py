"""Batch 98: outing pass with guardian permission."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta


class TestOutings(unittest.TestCase):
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
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.sid2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        allocation_service.allocate_room(self.sid, room)
        tm = datetime.now() + timedelta(days=1)
        self.start, self.back = tm.strftime("%Y-%m-%d 17:00"), tm.strftime("%Y-%m-%d 20:00")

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

    def _guardian(self):
        from app.services import outing_service as o
        self._as("Warden")
        o.set_guardian(self.sid, "Rakesh Rao", "Father", "98765 43210")

    def test_request_rules(self):
        from app.services import outing_service as o
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        with self.assertRaises(ValidationError):
            o.request_outing("City mall", "Shopping", self.start, self.back)
        self._guardian()
        self._as("Student", self.sid2)
        with self.assertRaises(ValidationError):
            o.request_outing("City mall", "Shopping", self.start, self.back)
        self._as("Student", self.sid)
        day = self.start[:10]
        for bad in ((f"{day} 05:00", f"{day} 08:00"), (f"{day} 17:00", f"{day} 16:00"), (f"{day} 17:00", f"{day} 22:30"),
                    ("2020-01-01 17:00", "2020-01-01 19:00"), ((datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d 17:00"),
                                                              (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d 19:00")), ("soon", "later")):
            with self.assertRaises(ValidationError):
                o.request_outing("City mall", "Shopping", *bad)
        oid = o.request_outing("City mall", "Shopping", self.start, self.back)
        with self.assertRaises(ValidationError):
            o.request_outing("Cinema", "Movie", self.start, self.back)
        self.assertEqual(o.my_outings()[0]["pass_number"], None)
        with self.assertRaises(ValidationError):
            o.render_pass_html(oid)

    def test_guardian_is_warden_only_and_validated(self):
        from app.services import outing_service as o
        from app.utils.validation import ValidationError
        for role in ("Administrator", "Security Staff", "Staff", "Accountant"):
            self._as(role)
            with self.assertRaises(ValidationError):
                o.set_guardian(self.sid, "Rakesh Rao", "Father", "9876543210")
        self._as("Warden")
        with self.assertRaises(ValidationError):
            o.set_guardian(self.sid, "Rakesh Rao", "Father", "12345")
        with self.assertRaises(ValidationError):
            o.set_guardian(self.sid, "Rakesh Rao", "Neighbour", "9876543210")
        o.set_guardian(self.sid, "Rakesh Rao", "Father", "9876543210")
        o.set_guardian(self.sid, "Rakesh Rao", "Father", "9876543211")
        self.assertEqual([g["phone"] for g in o.list_guardians() if g["student_id"] == self.sid], ["9876543211"])
        self._as("Student", self.sid)
        with self.assertRaises(ValidationError):
            o.set_guardian(self.sid, "Friend", "Other", "9876543210")

    def test_permission_then_pass_then_gate(self):
        from app.services import outing_service as o, gate_service
        from app.utils.validation import ValidationError
        from app.database.db import get_connection
        self._guardian()
        self._as("Student", self.sid)
        oid = o.request_outing("City mall", "Shopping", self.start, self.back)
        self._as("Security Staff")
        with self.assertRaises(ValidationError):
            o.list_requests()
        self._as("Warden")
        self.assertEqual(o.warden_summary()["pending"], 1)
        with self.assertRaises(ValidationError):
            o.grant(oid, "Telepathy", "Rakesh Rao")
        with self.assertRaises(ValidationError):
            o.grant(oid, o.MODES[0], "")
        number = o.grant(oid, o.MODES[0], "Rakesh Rao", "Confirmed for evening")
        with self.assertRaises(ValidationError):
            o.deny(oid, "Changed my mind")
        self._as("Student", self.sid)
        mine = o.my_outings()[0]
        self.assertEqual((mine["status"], mine["pass_number"]), ("Approved", number))
        path = o.print_pass(oid, self.tmp)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(number, text)
        self.assertIn(mine["pass_code"], text)
        self._as("Student", self.sid2)
        with self.assertRaises(ValidationError):
            o.print_pass(oid, self.tmp)
        self._as("Security Staff")
        with self.assertRaises(ValidationError):
            o.mark_left(number, "000000")
        with self.assertRaises(ValidationError):
            o.mark_left(number, mine["pass_code"])
        today = datetime.now()
        conn = get_connection()
        conn.execute("UPDATE outings SET out_at = ?, return_by = ? WHERE outing_id = ?",
                     (today.strftime("%Y-%m-%d %H:%M"), (today + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"), oid))
        conn.commit()
        conn.close()
        o.mark_left(number.lower(), mine["pass_code"])
        with self.assertRaises(ValidationError):
            o.mark_left(number, mine["pass_code"])
        self.assertEqual(o.security_summary()["out_now"], 1)
        self.assertFalse(o.mark_returned(number, mine["pass_code"]))
        self.assertEqual([g["direction"] for g in gate_service.list_log()][:2], ["In", "Out"])

    def test_late_return_is_recorded(self):
        from app.services import outing_service as o
        from app.database.db import get_connection
        self._guardian()
        self._as("Student", self.sid)
        oid = o.request_outing("City mall", "Shopping", self.start, self.back)
        self._as("Warden")
        number = o.grant(oid, o.MODES[1], "Rakesh Rao")
        self._as("Student", self.sid)
        code = o.my_outings()[0]["pass_code"]
        conn = get_connection()
        now = datetime.now()
        conn.execute("UPDATE outings SET out_at = ?, return_by = ? WHERE outing_id = ?",
                     ((now - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M"), (now + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M"), oid))
        conn.commit()
        self._as("Security Staff")
        o.mark_left(number, code)
        conn.execute("UPDATE outings SET return_by = ? WHERE outing_id = ?", ((now - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"), oid))
        conn.commit()
        conn.close()
        self.assertEqual(o.security_summary()["overdue"], 1)
        self.assertTrue(o.mark_returned(number, code))
        self._as("Warden")
        self.assertEqual(o.warden_summary()["late_30d"], 1)

    def test_deny_and_cancel(self):
        from app.services import outing_service as o
        from app.utils.validation import ValidationError
        self._guardian()
        self._as("Student", self.sid)
        oid = o.request_outing("City mall", "Shopping", self.start, self.back)
        self._as("Warden")
        with self.assertRaises(ValidationError):
            o.deny(oid, "")
        o.deny(oid, "Exam tomorrow")
        self._as("Student", self.sid)
        self.assertEqual(o.my_outings()[0]["status"], "Denied")
        oid2 = o.request_outing("Temple", "Visit", self.start, self.back)
        o.cancel(oid2)
        with self.assertRaises(ValidationError):
            o.cancel(oid2)

    def test_screens_have_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS
        for key, role in (("MyOutings", "Student"), ("Outings", "Warden"), ("PassCheck", "Security Staff")):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], [role])


if __name__ == "__main__":
    unittest.main()
