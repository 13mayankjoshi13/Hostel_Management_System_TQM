"""Batch 117: Auditor."""
import os
import tempfile
import tkinter as tk
import unittest


class TestAuditor(unittest.TestCase):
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
        session.set_session("auditor" if role == "Auditor" else "u", role, sid)

    def test_exclusive(self):
        from app.services import audit_findings_service as a
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Super Admin", "Accountant", "Head Warden", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (a.run_checks, a.check_summary, a.list_findings, a.open_count):
                with self.assertRaises(ValidationError):
                    fn()
            with self.assertRaises(ValidationError):
                a.raise_finding("Finance", "Title", "Details here", "High")
        from app.screens.main_window import ROLE_SCREENS
        for key in ("AuditChecks", "AuditFindings"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Auditor"])

    def test_checks_detect_and_do_not_modify(self):
        from app.services import audit_findings_service as a
        from app.database.db import get_connection
        conn = get_connection()
        conn.execute("INSERT INTO fee_charges (student_id, head, amount_paise, due_date, status, paid_at, created_by) "
                     "VALUES (?, 'Hostel fee', 1000, '2020-01-01', 'Paid', NULL, 'x')", (self.sid,))
        conn.commit()
        before = conn.execute("SELECT COUNT(*) FROM fee_charges").fetchone()[0]
        conn.close()
        self._as("Auditor")
        rows = a.run_checks()
        self.assertTrue(any(r["check"].startswith("Fee marked paid") for r in rows))
        self.assertEqual(len(a.check_summary()), len(a.CHECKS))
        conn = get_connection()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM fee_charges").fetchone()[0], before)
        conn.close()

    def test_findings_flow(self):
        from app.services import audit_findings_service as a
        from app.utils.validation import ValidationError
        self._as("Auditor")
        n = a.open_count()
        with self.assertRaises(ValidationError):
            a.raise_finding("Payroll", "Title", "Details here", "High")
        with self.assertRaises(ValidationError):
            a.raise_finding("Stock", "Title", "Details here", "Huge")
        fid = a.raise_finding("Stock", "Count mismatch", "Rice count differs from register.", "High")
        self.assertEqual(a.open_count(), n + 1)
        self.assertEqual(a.list_findings(True)[0]["finding_id"], fid)
        with self.assertRaises(ValidationError):
            a.close_finding(fid, "")
        a.close_finding(fid, "Recount done, register corrected.")
        with self.assertRaises(ValidationError):
            a.close_finding(fid, "Again and again")
        self.assertEqual(a.open_count(), n)

    def test_login_and_ui(self):
        from app.services import auth_service
        from app.screens.main_window import MainWindow
        self.assertEqual(auth_service.authenticate("auditor", "audit123", "Leadership")["role"], "Auditor")
        self._as("Auditor")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("AuditChecks", "AuditFindings"):
                win.screens[key].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
