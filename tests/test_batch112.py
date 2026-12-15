"""Batch 112: one-click demo logins and demo data for every role."""
import os
import tempfile
import tkinter as tk
import unittest
from unittest import mock


class TestDemoLogins(unittest.TestCase):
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

    def _count(self, table):
        from app.database.db import get_connection
        conn = get_connection()
        try:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        finally:
            conn.close()

    def test_every_quick_login_signs_in_and_opens_every_screen(self):
        from app.screens.login_screen import _QUICK_LOGINS
        from app.screens.main_window import MainWindow, _allowed_screens
        from app.services import auth_service
        from app.utils import session
        window = MainWindow(show_splash=False)
        for child in window.winfo_children():
            if child.winfo_class() == "Toplevel":
                child.destroy()
        errors = []
        try:
            with mock.patch("tkinter.messagebox.showerror", side_effect=lambda *a, **k: errors.append(a)), \
                    mock.patch("tkinter.messagebox.showinfo"), mock.patch("tkinter.messagebox.askyesno", return_value=False):
                for label, user, pwd, panel in _QUICK_LOGINS:
                    info = auth_service.authenticate(user, pwd, panel)
                    window._user = {"username": user, "role": info["role"]}
                    window._enter_user_ui(window._user)
                    for key in _allowed_screens(info["role"]):
                        window.show_screen(key)
                        window.update()
                    session.clear_session()
        finally:
            window.destroy()
        self.assertEqual(errors, [])

    def test_demo_data_exists_for_the_new_features(self):
        for table, minimum in (("bugs", 40), ("parent_messages", 4), ("outings", 3), ("emergency_sos", 2), ("roommate_concerns", 1),
                               ("renewal_rounds", 1), ("renewal_responses", 3), ("checkouts", 2), ("meal_optouts", 3),
                               ("work_orders", 3), ("deposits", 1), ("room_change_requests", 1)):
            self.assertGreaterEqual(self._count(table), minimum, table)
        statuses = {r[0] for r in __import__("app.database.db", fromlist=["x"]).get_connection().execute("SELECT DISTINCT status FROM bugs")}
        self.assertTrue({"Open", "In Progress", "Fixed", "Closed"} <= statuses)

    def test_seed_is_repeatable(self):
        from app.database.seed_demo_extra import seed_extra
        before = {t: self._count(t) for t in ("bugs", "parent_messages", "outings", "emergency_sos", "checkouts", "students")}
        seed_extra()
        self.assertEqual(before, {t: self._count(t) for t in before})

    def test_parent_and_warden_see_the_same_conversation(self):
        from app.utils import session
        from app.services import parent_message_service as pm
        from app.database.db import get_connection
        conn = get_connection()
        sid = conn.execute("SELECT student_id FROM users WHERE username = 'parent'").fetchone()[0]
        conn.close()
        session.set_session("parent", "Parent", sid)
        self.assertEqual(len(pm.messages()), 4)
        session.set_session("warden", "Warden")
        self.assertEqual(len(pm.messages(sid)), 4)


if __name__ == "__main__":
    unittest.main()
