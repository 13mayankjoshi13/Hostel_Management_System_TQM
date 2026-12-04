"""Batch 93: health tools belong to the Warden."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestHealth(unittest.TestCase):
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
        session.set_session("warden", "Warden")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _day(self, n):
        return (date.today() + timedelta(days=n)).isoformat()

    def test_only_warden_can_use_health_service(self):
        from app.services import health_service as h
        from app.utils import session
        from app.utils.validation import ValidationError
        for role in ("Administrator", "Accountant", "Staff", "Super Admin", "Student"):
            session.set_session("x", role, self.sid if role == "Student" else None)
            with self.assertRaises(ValidationError):
                h.summary()
            with self.assertRaises(ValidationError):
                h.open_visit(self.sid, "Fever", "Viral", "Rest", h.OUTCOMES[0])

    def test_visit_lifecycle(self):
        from app.services import health_service as h
        from app.utils.validation import ValidationError
        vid = h.open_visit(self.sid, "Fever", "Viral fever", "Rest", h.RESTING)
        self.assertEqual(h.summary()["resting"], 1)
        self.assertEqual(len(h.list_visits(resting_only=True)), 1)
        h.discharge(vid)
        self.assertEqual(h.summary()["resting"], 0)
        with self.assertRaises(ValidationError):
            h.discharge(vid)
        done = h.open_visit(self.sid, "Cut", "Minor wound", "Dressing", h.OUTCOMES[0])
        with self.assertRaises(ValidationError):
            h.discharge(done)
        with self.assertRaises(ValidationError):
            h.open_visit(self.sid, "Cut", "Minor wound", "Dressing", "Unknown")
        self.assertEqual(h.list_visits()[0]["visits_30d"], 2)

    def test_medicine_stock_rules(self):
        from app.services import health_service as h
        from app.utils.validation import ValidationError
        vid = h.open_visit(self.sid, "Fever", "Viral fever", "Rest", h.RESTING)
        ok = h.add_medicine("Paracetamol", "tablets", 10, 5, self._day(200))
        old = h.add_medicine("Old syrup", "bottles", 5, 1, self._day(-1))
        h.issue_medicine(vid, ok, 4)
        stock = {m["name"]: m for m in h.list_medicines()}
        self.assertEqual(stock["Paracetamol"]["quantity"], 6)
        self.assertTrue(stock["Old syrup"]["expired"])
        with self.assertRaises(ValidationError):
            h.issue_medicine(vid, old, 1)
        with self.assertRaises(ValidationError):
            h.issue_medicine(vid, ok, 99)
        self.assertEqual({m["name"]: m for m in h.list_medicines()}["Paracetamol"]["quantity"], 6)
        h.issue_medicine(vid, ok, 2)
        self.assertTrue({m["name"]: m for m in h.list_medicines()}["Paracetamol"]["low"])
        self.assertEqual(h.summary()["low_stock"], 1)
        self.assertEqual(h.summary()["expiry_issues"], 1)
        self.assertEqual(len(h.visit_medicines(vid)), 2)
        h.restock(ok, 50, self._day(300))
        self.assertEqual(h.summary()["low_stock"], 0)

    def test_certificate_rules(self):
        from app.services import health_service as h
        from app.utils.validation import ValidationError
        h.issue_certificate(self.sid, self._day(0), self._day(3), "Viral fever, rest advised")
        self.assertEqual(h.summary()["certificates_month"], 1 if date.today().month == date.fromisoformat(self._day(0)).month else 0)
        self.assertEqual(len(h.list_certificates()), 1)
        with self.assertRaises(ValidationError):
            h.issue_certificate(self.sid, self._day(3), self._day(0), "Reversed dates")
        with self.assertRaises(ValidationError):
            h.issue_certificate(self.sid, self._day(0), self._day(60), "Too long a rest")
        with self.assertRaises(ValidationError):
            h.issue_certificate(self.sid, self._day(-30), self._day(-28), "Back-dated far")

    def test_screens_belong_to_warden_and_no_medical_role_exists(self):
        from app.services import auth_service
        from app.utils.validation import validate_role, ValidationError
        from app.screens.main_window import ROLE_SCREENS
        self.assertNotIn("Medical Officer", auth_service.LOGIN_PANELS["Staff"])
        with self.assertRaises(ValidationError):
            validate_role("Medical Officer")
        for key in ("SickRoom", "Medicines", "Certificates"):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], ["Warden"])


if __name__ == "__main__":
    unittest.main()
