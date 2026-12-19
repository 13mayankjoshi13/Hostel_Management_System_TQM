"""Batch 116: Mess Committee."""
import os
import tempfile
import tkinter as tk
import unittest


class TestCommittee(unittest.TestCase):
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
        session.set_session("mess_committee" if role == "Mess Committee" else "u", role, sid)

    def test_exclusive(self):
        from app.services import committee_service as c
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Super Admin", "Staff", "Mess Staff", "Head Warden", "Counsellor", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (c.list_polls, c.list_meetings, c.meal_comments, c.open_poll_count, c.upcoming_count):
                with self.assertRaises(ValidationError):
                    fn()
            with self.assertRaises(ValidationError):
                c.create_poll("Which dish?", "Lunch", ["A", "B"])
        from app.screens.main_window import ROLE_SCREENS
        for key in ("MenuPolls", "MealComments", "CommitteeMeetings"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Mess Committee"])

    def test_poll_flow(self):
        from app.services import committee_service as c
        from app.utils.validation import ValidationError
        self._as("Mess Committee")
        with self.assertRaises(ValidationError):
            c.create_poll("Which dish?", "Lunch", ["A", "a"])
        with self.assertRaises(ValidationError):
            c.create_poll("Which dish?", "Brunch", ["A", "B"])
        pid = c.create_poll("Pick Friday lunch", "Lunch", ["Rajma", "Kadhi", ""])
        self._as("Student", self.sid)
        poll = next(p for p in c.open_polls_for_student() if p["poll_id"] == pid)
        a, b = poll["options"][0]["option_id"], poll["options"][1]["option_id"]
        c.vote(pid, a)
        c.vote(pid, b)
        with self.assertRaises(ValidationError):
            c.vote(pid, 99999)
        self._as("Mess Committee")
        res = next(p for p in c.list_polls() if p["poll_id"] == pid)
        self.assertEqual(res["total"], 1)
        self.assertEqual({o["label"]: o["votes"] for o in res["options"]}, {"Rajma": 0, "Kadhi": 1})
        c.close_poll(pid)
        with self.assertRaises(ValidationError):
            c.close_poll(pid)
        self._as("Student", self.sid)
        with self.assertRaises(ValidationError):
            c.vote(pid, a)

    def test_meetings_and_comments(self):
        from app.services import committee_service as c
        from app.utils.validation import ValidationError
        self._as("Mess Committee")
        with self.assertRaises(ValidationError):
            c.schedule_meeting("2020-01-01", "Old meeting agenda")
        mid = c.schedule_meeting("2099-01-01", "Plan the festival meal")
        c.record_minutes(mid, "Agreed on a special dinner.")
        with self.assertRaises(ValidationError):
            c.cancel_meeting(mid)
        comments = c.meal_comments(30)
        self.assertTrue(comments)
        self.assertNotIn("student_id", comments[0])

    def test_login_and_ui(self):
        from app.services import auth_service
        from app.screens.main_window import MainWindow
        self.assertEqual(auth_service.authenticate("mess_committee", "committee123", "Mess Committee")["role"], "Mess Committee")
        self._as("Mess Committee")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("MenuPolls", "MealComments", "CommitteeMeetings"):
                win.screens[key].refresh()
            self._as("Student", self.sid)
            win.screens["MyMess"].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
