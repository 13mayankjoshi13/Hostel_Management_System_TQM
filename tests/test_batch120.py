"""Batch 120: separate login panel for every stakeholder."""
import os
import tempfile
import tkinter as tk
import unittest


class TestStakeholderLogin(unittest.TestCase):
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

    STAKEHOLDERS = (("Head Warden", "head_warden", "headwarden123"), ("Counsellor", "counsellor", "counsel123"),
                    ("Mess Committee", "mess_committee", "committee123"), ("Auditor", "auditor", "audit123"),
                    ("Alumni", "alumni", "alumni123"), ("Inspector", "inspector", "inspect123"))

    def test_each_stakeholder_has_own_panel(self):
        from app.services import auth_service
        for role, user, pwd in self.STAKEHOLDERS:
            self.assertEqual(auth_service.LOGIN_PANELS[role], (role,))
            self.assertEqual(auth_service.panel_for_role(role), role)
            self.assertEqual(auth_service.authenticate(user, pwd, role)["role"], role)
            others = [p for p in auth_service.LOGIN_PANELS if p != role]
            from app.utils.validation import ValidationError
            for p in others[:3]:
                with self.assertRaises(ValidationError):
                    auth_service.authenticate(user, pwd, p)
        self.assertNotIn("Leadership", auth_service.LOGIN_PANELS)

    def test_login_screen_one_click_per_panel(self):
        import tkinter as tk
        from app.screens.login_screen import LoginScreen, _PANEL_TEXT
        from app.theme import get_fonts
        root = tk.Tk()
        try:
            fonts = get_fonts()
            got = []
            for role, user, pwd in self.STAKEHOLDERS:
                self.assertIn(role, _PANEL_TEXT)
                win = LoginScreen(root, fonts, got.append)
                win.select_panel(role)
                win.update()
                self.assertTrue(win.demo_box.winfo_ismapped())
                self.assertEqual(len(win.demo_buttons), 1)
                self.assertIn(user, win.demo_hint.cget("text"))
                win.demo_buttons[0].invoke()
            self.assertEqual([u["role"] for u in got], [r for r, _, _ in self.STAKEHOLDERS])
            win = LoginScreen(root, fonts, got.append)
            win.select_panel("Student")
            win.update()
            self.assertEqual([b.cget("text") for b in win.demo_buttons], ["One-click demo login: Student"])
            win.select_panel("Staff")
            win.update()
            self.assertEqual([b.cget("text") for b in win.demo_buttons],
                             ["Warden", "Staff", "Security", "Mess", "Maintenance", "Housekeeping", "Accountant"])
            win.destroy()
        finally:
            root.destroy()

    def test_seeded_data_per_stakeholder(self):
        from app.database.db import get_connection
        conn = get_connection()
        try:
            for table in ("escalations", "counselling_sessions", "menu_polls", "committee_meetings", "audit_findings",
                          "guest_stays", "guest_profiles", "inspection_visits", "corrective_actions"):
                self.assertGreaterEqual(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 1, table)
        finally:
            conn.close()
