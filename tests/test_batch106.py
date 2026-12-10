"""Batch 106: renewal reminders and close at deadline."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestRenewalAuto(unittest.TestCase):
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
        self.s = [student_service.add_student(["Arjun Rao", "Dev Patel", "Kabir Shah"][i - 1], f"AB10{i}", f"98765432{i:02d}", "Male") for i in range(1, 4)]
        self.rooms = [room_service.add_room(f"R{i}", "Single", 1, 1) for i in range(1, 4)]
        for st, rm in zip(self.s, self.rooms):
            allocation_service.allocate_room(st, rm)
        self.deadline = (date.today() + timedelta(days=5)).isoformat()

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

    def test_remind_and_close_if_due(self):
        from app.services import renewal_service as r, notice_service
        from app.utils.validation import ValidationError
        from app.database.db import get_connection
        rid = r.open_round("Spring 2027", self.deadline)
        self._as("Student", self.s[0]); r.respond("Release")
        self._as("Administrator")
        self.assertEqual(r.remind_waiting(), {"sent": 2, "already_reminded": 0})
        self.assertEqual(r.remind_waiting(), {"sent": 0, "already_reminded": 2})
        self._as("Student", self.s[1])
        self.assertEqual([n["title"] for n in notice_service.notices_for_student()], ["Room renewal reminder"])
        self._as("Administrator")
        self.assertIsNone(r.close_if_due())
        conn = get_connection(); conn.execute("UPDATE renewal_rounds SET deadline = date('now','-1 day')"); conn.commit(); conn.close()
        self.assertEqual(r.close_if_due(), {"released": 1, "kept": 0, "no_reply": 2})
        self.assertIsNone(r.close_if_due())
        with self.assertRaises(ValidationError):
            r.remind_waiting()

    def test_guards(self):
        from app.services import renewal_service as r
        r.open_round("Spring 2027", self.deadline)
        for role in ("Warden", "Student", "Staff", "Parent"):
            self._as(role, self.s[0])
            with self.assertRaises(Exception):
                r.remind_waiting()
            with self.assertRaises(Exception):
                r.close_if_due()


if __name__ == "__main__":
    unittest.main()
