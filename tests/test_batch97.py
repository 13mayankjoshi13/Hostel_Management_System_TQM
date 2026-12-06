"""Batch 97: students see fee charges and certificates; final ownership audit."""
import os
import tempfile
import unittest


class TestStudentViews(unittest.TestCase):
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
        from app.services import student_service
        session.set_session("admin", "Administrator")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.sid2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_student_sees_own_fee_charges_only(self):
        from datetime import date, timedelta
        from app.services import finance_service as f, student_portal_service as p
        from app.utils import session
        from app.utils.validation import ValidationError
        session.set_session("acc", "Accountant")
        f.raise_charge(self.sid, "Hostel rent", 5000, (date.today() - timedelta(days=2)).isoformat())
        f.raise_charge(self.sid2, "Mess fee", 3000, (date.today() + timedelta(days=9)).isoformat())
        session.set_session("arjun", "Student", self.sid)
        mine = p.my_fees()
        self.assertEqual([(c["head"], c["amount_paise"], c["overdue"]) for c in mine], [("Hostel rent", 500000, 1)])
        session.set_session("w", "Warden")
        with self.assertRaises(ValidationError):
            p.my_fees()

    def test_student_sees_own_certificates_only(self):
        from datetime import date, timedelta
        from app.services import health_service as h, student_portal_service as p
        from app.utils import session
        session.set_session("w", "Warden")
        h.issue_certificate(self.sid, date.today().isoformat(), (date.today() + timedelta(days=2)).isoformat(), "Viral fever, rest advised")
        session.set_session("arjun", "Student", self.sid)
        self.assertEqual(len(p.my_certificates()), 1)
        session.set_session("dev", "Student", self.sid2)
        self.assertEqual(p.my_certificates(), [])


class TestOwnershipAudit(unittest.TestCase):
    def test_every_screen_has_exactly_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS, SHARED_SCREENS, _NAV_ITEMS
        nav = {key for key, _, _ in _NAV_ITEMS}
        for role, screens in ROLE_SCREENS.items():
            for key in screens:
                self.assertIn(key, nav, f"{role}: {key} has no menu entry")
        for key in nav - set(SHARED_SCREENS):
            owners = [r for r, s in ROLE_SCREENS.items() if key in s]
            self.assertEqual(len(owners), 1, f"{key} owners: {owners}")

    def test_shared_screens_are_only_the_intended_ones(self):
        from app.screens.main_window import SHARED_SCREENS
        self.assertEqual(set(SHARED_SCREENS), {"Settings", "Dashboard", "Duty", "ShiftLog"})


if __name__ == "__main__":
    unittest.main()
