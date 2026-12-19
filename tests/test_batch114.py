"""Batch 114: Head Warden / Chief Warden."""
import os
import tempfile
import tkinter as tk
import unittest


class TestDean(unittest.TestCase):
    def setUp(self):
        self.ready = False
        try:
            tk.Tk().destroy()
        except tk.TclError:
            self.skipTest("no display available")
        self.tmp = tempfile.mkdtemp()
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        self._original = (config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV)
        config.DATABASE_PATH = db_module.DATABASE_PATH = os.path.join(self.tmp, "t.db")
        ls.ERROR_LOG_CSV = os.path.join(self.tmp, "e.csv")
        ls.AUDIT_LOG_CSV = os.path.join(self.tmp, "a.csv")
        db_module.initialize_database(config.DATABASE_PATH)
        from app.services.auth_service import ensure_default_admin
        from app.database.seed_demo import seed_test_accounts_and_data
        from app.database.seed_demo_extra import seed_extra
        ensure_default_admin()
        seed_test_accounts_and_data()
        seed_extra()
        from app.database.db import get_connection
        conn = get_connection()
        self.sid = conn.execute("SELECT student_id FROM users WHERE username = 'student'").fetchone()[0]
        self.other = conn.execute("SELECT student_id FROM students WHERE student_id != ? LIMIT 1", (self.sid,)).fetchone()[0]
        conn.close()
        self.ready = True

    def tearDown(self):
        if not self.ready:
            return
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._original

    def _as(self, role, sid=None):
        from app.utils import session
        session.set_session("u" if role != "Head Warden" else "head_warden", role, sid)

    def test_exclusive_to_dean(self):
        from app.services import dean_service
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Super Admin", "Staff", "Accountant", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (dean_service.overview, dean_service.staff_review, dean_service.list_escalations, dean_service.open_count):
                with self.assertRaises(ValidationError):
                    fn()
            with self.assertRaises(ValidationError):
                dean_service.decide(1, "Approve", "ok fine")

    def test_screens_not_shared(self):
        from app.screens.main_window import ROLE_SCREENS
        for key in ("DeanHome", "DeanEscalations"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Head Warden"])
        self.assertEqual(ROLE_SCREENS["Head Warden"][:2], ["DeanHome", "DeanEscalations"])

    def test_escalate_and_decide(self):
        from app.services import dean_service
        from app.utils.validation import ValidationError
        self._as("Head Warden")
        before = dean_service.open_count()
        self.assertGreaterEqual(before, 2)
        o = dean_service.overview()
        self.assertEqual(o["escalations"], before)
        with self.assertRaises(ValidationError):
            dean_service.escalate("Other", "Title", "Details here")
        self._as("Warden")
        eid = dean_service.escalate("Policy exception", "Late gate pass", "Allow gate until 11 pm for the fest.")
        self._as("Head Warden")
        with self.assertRaises(ValidationError):
            dean_service.decide(eid, "Approve", "")
        with self.assertRaises(ValidationError):
            dean_service.decide(eid, "Maybe", "note here")
        dean_service.decide(eid, "Return", "Need the date range.")
        self.assertEqual(dean_service.open_count(), before)
        with self.assertRaises(ValidationError):
            dean_service.decide(eid, "Approve", "second time")

    def test_login_and_screens(self):
        from app.services import auth_service
        from app.screens.login_screen import _QUICK_LOGINS
        self.assertIn(("Head Warden", "head_warden", "headwarden123", "Head Warden"), _QUICK_LOGINS)
        user = auth_service.authenticate("head_warden", "headwarden123", "Head Warden")
        self.assertEqual(user["role"], "Head Warden")
        self.assertEqual(auth_service.panel_for_role("Head Warden"), "Head Warden")

    def test_ui_opens(self):
        from app.screens.main_window import MainWindow
        self._as("Head Warden")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("DeanHome", "DeanEscalations"):
                win.screens[key].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
