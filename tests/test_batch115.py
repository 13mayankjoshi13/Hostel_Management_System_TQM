"""Batch 115: Counsellor."""
import os
import tempfile
import tkinter as tk
import unittest


class TestCounsellor(unittest.TestCase):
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
        session.set_session("counsellor" if role == "Counsellor" else "u", role, sid)

    def test_exclusive_to_counsellor(self):
        from app.services import counselling_service as c
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Super Admin", "Staff", "Head Warden", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (c.list_sessions, c.open_count, c.trends):
                with self.assertRaises(ValidationError):
                    fn()
            with self.assertRaises(ValidationError):
                c.complete(1, "some note")

    def test_screens_not_shared(self):
        from app.screens.main_window import ROLE_SCREENS
        for key in ("Counselling", "WellbeingTrends"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Counsellor"])

    def test_flow(self):
        from app.services import counselling_service as c
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        mine = c.my_requests()
        self.assertEqual(len(mine), 1)
        with self.assertRaises(ValidationError):
            c.request_session("Studies", "again")
        c.cancel_request(mine[0]["session_id"])
        sid = c.request_session("Family", "Need to talk")
        self.assertEqual(c.my_requests()[0]["session_id"], sid)
        self._as("Warden")
        with self.assertRaises(ValidationError):
            c.refer(self.sid, "x")
        with self.assertRaises(ValidationError):
            c.refer(self.sid, "Seems withdrawn lately")
        self._as("Counsellor")
        with self.assertRaises(ValidationError):
            c.schedule(sid, "2020-01-01 10:00")
        c.schedule(sid, "2099-01-01 10:00")
        with self.assertRaises(ValidationError):
            c.decline(sid, "no")
        c.complete(sid, "Talked it through.")
        with self.assertRaises(ValidationError):
            c.complete(sid, "Again and again.")
        t = c.trends()
        self.assertTrue(t["by_topic"])
        self.assertNotIn("student_name", str(t))

    def test_login_and_ui(self):
        from app.services import auth_service
        from app.screens.main_window import MainWindow
        user = auth_service.authenticate("counsellor", "counsel123", "Counsellor")
        self.assertEqual(user["role"], "Counsellor")
        self._as("Counsellor")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("Counselling", "WellbeingTrends"):
                win.screens[key].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
