"""Batch 101: fee reminders and due-soon flags."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestFeeReminders(unittest.TestCase):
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
        from app.services import student_service, finance_service as f
        session.set_session("admin", "Administrator")
        self.s1 = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.s2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        self.s3 = student_service.add_student("Kabir Shah", "AB1003", "9876543203", "Male")
        session.set_session("acc", "Accountant")
        day = lambda n: (date.today() + timedelta(days=n)).isoformat()
        f.raise_charge(self.s1, "Hostel rent", 5000, day(-10))
        f.raise_charge(self.s2, "Mess fee", 3000, day(3))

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

    def test_single_reminder_reaches_student_and_parent_once_a_day(self):
        from app.services import finance_service as f, notice_service, parent_service
        from app.utils.validation import ValidationError
        self.assertEqual(f.send_reminder(self.s1), 500000)
        with self.assertRaises(ValidationError):
            f.send_reminder(self.s1)
        with self.assertRaises(ValidationError):
            f.send_reminder(self.s3)
        row = [d for d in f.dues() if d["student_id"] == self.s1][0]
        self.assertEqual(row["last_reminder"], date.today().isoformat())
        self.assertEqual(row["followups"], 1)
        self._as("Student", self.s1)
        notices = notice_service.notices_for_student(self.s1)
        self.assertEqual(notices[0]["title"], "Fee payment reminder")
        self.assertIn("Rs 5,000", notices[0]["body"])
        self._as("Student", self.s2)
        self.assertEqual([n for n in notice_service.notices_for_student(self.s2) if n["title"] == "Fee payment reminder"], [])
        self._as("Parent", self.s1)
        self.assertEqual(parent_service.notices_and_events()["notices"][0]["title"], "Fee payment reminder")

    def test_remind_all_only_overdue_and_skips_reminded(self):
        from app.services import finance_service as f
        self.assertEqual(f.send_reminders_overdue(), {"sent": 1, "already_reminded": 0})
        self.assertEqual(f.send_reminders_overdue(), {"sent": 0, "already_reminded": 1})
        self.assertIsNone([d for d in f.dues() if d["student_id"] == self.s2][0]["last_reminder"])

    def test_only_accountant_sends(self):
        from app.services import finance_service as f
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Staff", "Super Admin"):
            self._as(role)
            with self.assertRaises(ValidationError):
                f.send_reminder(self.s1)
            with self.assertRaises(ValidationError):
                f.send_reminders_overdue()

    def test_due_soon_flags(self):
        from app.services import student_portal_service as p, parent_service
        self._as("Student", self.s2)
        self.assertEqual([(c["overdue"], c["due_soon"]) for c in p.my_fees()], [(0, 1)])
        self._as("Student", self.s1)
        self.assertEqual([(c["overdue"], c["due_soon"]) for c in p.my_fees()], [(1, 0)])
        self._as("Parent", self.s2)
        self.assertEqual([c["due_soon"] for c in parent_service.fees()["charges"]], [1])


if __name__ == "__main__":
    unittest.main()
