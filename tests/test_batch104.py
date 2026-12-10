"""Batch 104: meal opt-out and mess headcount."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestHeadcount(unittest.TestCase):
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
        self.s = [student_service.add_student(n, f"AB10{i}", f"98765432{i:02d}", "Male")
                  for i, n in enumerate(["Arjun Rao", "Dev Patel", "Kabir Shah"], 1)]
        for i, st in enumerate(self.s):
            allocation_service.allocate_room(st, room_service.add_room(f"R{i}", "Single", 1, 1))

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

    def test_headcount(self):
        from app.services import mess_service as m
        today = (date.today() + timedelta(days=1)).isoformat()
        self._as("Student", self.s[0]); m.opt_out(today, "Lunch"); m.opt_out(today, "Lunch")
        self._as("Student", self.s[1]); m.opt_out(today, "Lunch"); m.opt_out(today, "Dinner")
        self.assertEqual([o["meal"] for o in m.my_opt_outs()], ["Dinner", "Lunch"])
        m.cancel_opt_out(today, "Dinner")
        self._as("Mess Staff")
        lunch = next(h for h in m.headcount() if h["date"] == today and h["meal"] == "Lunch")
        self.assertEqual((lunch["hostellers"], lunch["skipping"], lunch["plates"]), (3, 2, 1))
        dinner = next(h for h in m.headcount() if h["date"] == today and h["meal"] == "Dinner")
        self.assertEqual(dinner["plates"], 3)

    def test_leave_not_double_counted(self):
        from app.services import mess_service as m, leave_service
        today = (date.today() + timedelta(days=1)).isoformat()
        self._as("Student", self.s[0]); m.opt_out(today, "Lunch")
        self._as("Warden")
        leave_service.record_leave(self.s[0], today, (date.today() + timedelta(days=1)).isoformat(), "Home visit")
        self._as("Mess Staff")
        lunch = next(h for h in m.headcount() if h["date"] == today and h["meal"] == "Lunch")
        self.assertEqual((lunch["on_leave"], lunch["skipping"], lunch["plates"]), (1, 0, 2))

    def test_validation_and_guards(self):
        from app.services import mess_service as m
        from app.utils.validation import ValidationError
        self._as("Student", self.s[0])
        for day, meal in (((date.today() - timedelta(days=1)).isoformat(), "Lunch"),
                          ((date.today() + timedelta(days=30)).isoformat(), "Lunch"),
                          (date.today().isoformat(), "Brunch"), ("bad", "Lunch")):
            with self.assertRaises(ValidationError):
                m.opt_out(day, meal)
        for role in ("Warden", "Staff", "Parent", "Administrator"):
            self._as(role, self.s[0])
            with self.assertRaises(Exception):
                m.headcount()
        self._as("Mess Staff")
        with self.assertRaises(Exception):
            m.opt_out(date.today().isoformat(), "Lunch")


if __name__ == "__main__":
    unittest.main()
