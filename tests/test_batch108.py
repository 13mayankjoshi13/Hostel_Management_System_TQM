"""Batch 108: room checkout and clearance."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestCheckout(unittest.TestCase):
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
        from app.services import student_service, room_service, allocation_service
        session.set_session("admin", "Administrator")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(self.sid, room_service.add_room("R1", "Single", 1, 1))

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

    def _unpaid_fine(self):
        from app.database.db import get_connection
        conn = get_connection()
        conn.execute("INSERT INTO fines (student_id, amount_paise, reason, status) VALUES (?,?,?,?)",
                     (self.sid, 50000, "Damage", "Unpaid"))
        conn.commit(); conn.close()

    def test_full_flow(self):
        from app.services import checkout_service as c, student_portal_service as sp
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        day = (date.today() + timedelta(days=3)).isoformat()
        cid = c.request_checkout(day, "Course finished")
        with self.assertRaises(ValidationError):
            c.request_checkout(day, "Again")
        self._as("Warden")
        with self.assertRaises(ValidationError):
            c.complete_checkout(cid, "Keys returned")
        self._as("Accountant")
        self.assertEqual(c.pending_dues()[0]["owed"], 0)
        c.clear_dues(cid)
        self._as("Warden")
        self.assertEqual(c.open_count(), 1)
        with self.assertRaises(ValidationError):
            c.complete_checkout(cid, "")
        c.complete_checkout(cid, "Keys returned, room undamaged")
        self._as("Student", self.sid)
        self.assertIsNone(sp.my_room())
        self.assertEqual(c.my_checkout()["status"], "Completed")

    def test_dues_block_and_cancel(self):
        from app.services import checkout_service as c
        from app.utils.validation import ValidationError
        self._unpaid_fine()
        self._as("Student", self.sid)
        cid = c.request_checkout(date.today().isoformat(), "Leaving early")
        self.assertEqual(c.my_checkout()["owed"], 50000)
        self._as("Accountant")
        with self.assertRaises(ValidationError):
            c.clear_dues(cid)
        self._as("Student", self.sid)
        c.cancel_checkout()
        with self.assertRaises(ValidationError):
            c.cancel_checkout()

    def test_decline_and_validation(self):
        from app.services import checkout_service as c
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        for day in ("2020-01-01", "bad", (date.today() + timedelta(days=90)).isoformat()):
            with self.assertRaises(ValidationError):
                c.request_checkout(day, "Reason ok")
        with self.assertRaises(ValidationError):
            c.request_checkout(date.today().isoformat(), "x")
        cid = c.request_checkout(date.today().isoformat(), "Leaving")
        self._as("Warden")
        with self.assertRaises(ValidationError):
            c.decline_checkout(cid, "")
        c.decline_checkout(cid, "Exams ongoing")
        self.assertEqual(c.list_requests(False)[0]["status"], "Declined")

    def test_parent_sees_checkout(self):
        from app.services import checkout_service as c, parent_service
        self._as("Parent", self.sid)
        self.assertIsNone(parent_service.overview()["checkout"])
        self._as("Student", self.sid)
        c.request_checkout(date.today().isoformat(), "Leaving")
        self._as("Parent", self.sid)
        self.assertEqual(parent_service.overview()["checkout"]["status"], "Requested")

    def test_ownership(self):
        from app.services import checkout_service as c
        self._as("Student", self.sid)
        cid = c.request_checkout(date.today().isoformat(), "Leaving")
        calls = {"Warden": [c.pending_dues, lambda: c.clear_dues(cid)],
                 "Accountant": [c.list_requests, c.open_count, lambda: c.complete_checkout(cid, "ok ok"), lambda: c.decline_checkout(cid, "no no")],
                 "Staff": [c.pending_dues, c.list_requests], "Parent": [c.my_checkout, c.list_requests],
                 "Administrator": [c.pending_dues, c.list_requests, lambda: c.complete_checkout(cid, "ok ok")]}
        for role, fns in calls.items():
            self._as(role, self.sid)
            for fn in fns:
                with self.assertRaises(Exception, msg=f"{role} {fn}"):
                    fn()
        from app.screens.main_window import ROLE_SCREENS
        self.assertEqual([r for r, v in ROLE_SCREENS.items() if "Checkouts" in v], ["Warden"])


if __name__ == "__main__":
    unittest.main()
