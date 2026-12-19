"""Batch 119: Inspector."""
import os
import tempfile
import tkinter as tk
import unittest


class TestInspector(unittest.TestCase):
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
        session.set_session("inspector" if role == "Inspector" else "u", role, sid)

    def _all_pass(self, kind, fails=()):
        from app.services import inspector_service as s
        out = []
        for i in range(len(s.checklist(kind))):
            out.append(("Fail", "Needs repair") if i in fails else ("Pass", ""))
        return out

    def test_exclusive(self):
        from datetime import date
        from app.services import inspector_service as s
        from app.utils.validation import ValidationError
        for role in ("Administrator", "Super Admin", "Staff", "Head Warden", "Auditor", "Alumni", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (s.list_visits, s.followups, s.awaiting_verification_count, s.list_actions, s.warden_open_count):
                with self.assertRaises(ValidationError):
                    fn()
        self._as("Inspector")
        for fn in (s.list_actions, s.warden_open_count):
            with self.assertRaises(ValidationError):
                fn()
        self._as("Warden")
        for fn in (s.list_visits, s.followups):
            with self.assertRaises(ValidationError):
                fn()
        with self.assertRaises(ValidationError):
            s.record_visit("Fire", date.today().isoformat(), "Summary text", self._all_pass("Fire"))
        from app.screens.main_window import ROLE_SCREENS
        for key in ("InspectionVisits", "InspectorFollowups"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Inspector"])
        self.assertEqual([r for r, k in ROLE_SCREENS.items() if "CorrectiveActions" in k], ["Warden"])

    def test_record_rules_and_result(self):
        from datetime import date, timedelta
        from app.services import inspector_service as s
        from app.utils.validation import ValidationError
        self._as("Inspector")
        today = date.today().isoformat()
        with self.assertRaises(ValidationError):
            s.record_visit("Water", today, "Summary text", [])
        with self.assertRaises(ValidationError):
            s.record_visit("Fire", (date.today() + timedelta(days=1)).isoformat(), "Summary text", self._all_pass("Fire"))
        with self.assertRaises(ValidationError):
            s.record_visit("Fire", today, "Summary text", self._all_pass("Fire")[:3])
        bad = self._all_pass("Fire")
        bad[0] = ("Fail", "")
        with self.assertRaises(ValidationError):
            s.record_visit("Fire", today, "Summary text", bad)
        v = s.record_visit("Health", today, "All good here", self._all_pass("Health"))
        self.assertEqual(next(x for x in s.list_visits() if x["visit_id"] == v)["result"], "Pass")
        v2 = s.record_visit("Health", today, "Two problems found", self._all_pass("Health", (0, 1)))
        self.assertEqual(next(x for x in s.list_visits() if x["visit_id"] == v2)["result"], "Conditional")
        v3 = s.record_visit("Health", today, "Many problems found", self._all_pass("Health", (0, 1, 2)))
        row = next(x for x in s.list_visits() if x["visit_id"] == v3)
        self.assertEqual((row["result"], row["open_actions"]), ("Fail", 3))

    def test_action_lifecycle(self):
        from datetime import date
        from app.services import inspector_service as s
        from app.utils.validation import ValidationError
        self._as("Inspector")
        v = s.record_visit("Fire", date.today().isoformat(), "One exit blocked", self._all_pass("Fire", (1,)))
        aid = next(a["action_id"] for a in s.followups() if a["visit_id"] == v)
        with self.assertRaises(ValidationError):
            s.verify(aid, "Looks fine now")
        self._as("Warden")
        before = s.warden_open_count()
        with self.assertRaises(ValidationError):
            s.mark_done(aid, "")
        s.mark_done(aid, "Cleared the exit.")
        self.assertEqual(s.warden_open_count(), before - 1)
        with self.assertRaises(ValidationError):
            s.mark_done(aid, "Again and again")
        self._as("Inspector")
        s.reopen(aid, "Still blocked on inspection.")
        self._as("Warden")
        s.mark_done(aid, "Moved the bicycle stand.")
        self._as("Inspector")
        n = s.awaiting_verification_count()
        s.verify(aid, "Verified on site.")
        self.assertEqual(s.awaiting_verification_count(), n - 1)
        with self.assertRaises(ValidationError):
            s.verify(aid, "Twice")

    def test_login_and_ui(self):
        from app.services import auth_service
        from app.screens.main_window import MainWindow
        self.assertEqual(auth_service.authenticate("inspector", "inspect123", "Inspector")["role"], "Inspector")
        self._as("Inspector")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("InspectionVisits", "InspectorFollowups"):
                win.screens[key].refresh()
            self._as("Warden")
            win.screens["CorrectiveActions"].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
