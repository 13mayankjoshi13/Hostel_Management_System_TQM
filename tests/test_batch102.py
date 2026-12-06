"""Batch 102: semester room renewal."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestRenewal(unittest.TestCase):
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

    def test_flow(self):
        from app.services import renewal_service as r
        from app.utils.validation import ValidationError
        rid = r.open_round("Spring 2027", self.deadline)
        with self.assertRaises(ValidationError):
            r.open_round("Again 2027", self.deadline)
        self._as("Student", self.s[0]); r.respond("Keep"); r.respond("Release")
        self._as("Student", self.s[1]); r.respond("Keep")
        with self.assertRaises(ValidationError):
            r.respond("Maybe")
        self._as("Administrator")
        self.assertEqual(r.counts(), {"open": True, "keep": 1, "release": 1, "waiting": 1})
        res = r.close_round(rid)
        self.assertEqual(res, {"released": 1, "kept": 1, "no_reply": 1})
        from app.services import student_portal_service as sp
        self._as("Student", self.s[0]); self.assertIsNone(sp.my_room())
        self._as("Student", self.s[2]); self.assertIsNotNone(sp.my_room())
        self._as("Student", self.s[1]); self.assertIsNone(r.my_renewal())

    def test_validation_and_guards(self):
        from app.services import renewal_service as r
        from app.utils.validation import ValidationError
        from app.utils import session
        for bad in ("2020-01-01", "nope", (date.today() + timedelta(days=400)).isoformat()):
            with self.assertRaises(ValidationError):
                r.open_round("Spring 2027", bad)
        r.open_round("Spring 2027", self.deadline)
        for role in ("Warden", "Student", "Staff", "Parent"):
            self._as(role, self.s[0])
            with self.assertRaises(session.PermissionDenied if hasattr(session, "PermissionDenied") else Exception):
                r.open_round("X Term", self.deadline)
        self._as("Warden"); 
        with self.assertRaises(Exception):
            r.counts()

    def test_parent_sees_answer(self):
        from app.services import renewal_service as r, parent_service
        r.open_round("Spring 2027", self.deadline)
        self._as("Student", self.s[0]); r.respond("Keep")
        self._as("Parent", self.s[0])
        self.assertEqual(parent_service.overview()["renewal"]["choice"], "Keep")
        with self.assertRaises(Exception):
            r.respond("Release")


class TestRenewalUI(unittest.TestCase):
    def test_screens(self):
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        root.withdraw()
        from app.screens.main_window import ROLE_SCREENS
        self.assertIn("Renewals", ROLE_SCREENS["Administrator"])
        owners = [r for r, v in ROLE_SCREENS.items() if "Renewals" in v]
        self.assertEqual(owners, ["Administrator"])
        root.destroy()


if __name__ == "__main__":
    unittest.main()
