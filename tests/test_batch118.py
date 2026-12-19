"""Batch 118: Alumni / visiting guest."""
import os
import tempfile
import tkinter as tk
import unittest


class TestGuest(unittest.TestCase):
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
        session.set_session("alumni" if role == "Alumni" else "u", role, sid)

    def test_exclusive(self):
        from app.services import guest_service as g
        from app.utils.validation import ValidationError
        for role in ("Administrator", "Super Admin", "Staff", "Security Staff", "Head Warden", "Student", "Parent"):
            self._as(role, self.sid if role in ("Student", "Parent") else None)
            for fn in (g.list_stays, g.pending_count, g.my_stays, g.my_profile):
                with self.assertRaises(ValidationError):
                    fn()
        self._as("Alumni")
        for fn in (g.list_stays, g.pending_count):
            with self.assertRaises(ValidationError):
                fn()
        from app.screens.main_window import ROLE_SCREENS
        for key in ("AlumniStays", "AlumniProfile"):
            self.assertEqual([r for r, k in ROLE_SCREENS.items() if key in k], ["Alumni"])
        self.assertEqual([r for r, k in ROLE_SCREENS.items() if "GuestStays" in k], ["Warden"])

    def test_profile_and_request_rules(self):
        from datetime import date, timedelta
        from app.services import guest_service as g
        from app.utils.validation import ValidationError
        self._as("Alumni")
        day = (date.today() + timedelta(days=3)).isoformat()
        with self.assertRaises(ValidationError):
            g.save_profile("A", 2019, "", "123")
        g.save_profile("Rohit Sharma", 2019, "Infosys", "9876500011")
        for args in (("2020-01-01", 1, 1, "Visit the campus"), (day, 8, 1, "Visit the campus"), (day, 1, 5, "Visit the campus"), (day, 1, 1, "x")):
            with self.assertRaises(ValidationError):
                g.request_stay(*args)
        for s in g.my_stays():
            if s["status"] in ("Requested", "Approved"):
                g.cancel_stay(s["stay_id"])
        g.request_stay(day, 1, 1, "Visit the campus")
        g.request_stay(day, 1, 1, "Visit the campus again")
        with self.assertRaises(ValidationError):
            g.request_stay(day, 1, 1, "A third open stay")

    def test_warden_flow_and_overlap(self):
        from datetime import date, timedelta
        from app.services import guest_service as g
        from app.utils.validation import ValidationError
        self._as("Alumni")
        for s in g.my_stays():
            if s["status"] in ("Requested", "Approved"):
                g.cancel_stay(s["stay_id"])
        day = (date.today() + timedelta(days=60)).isoformat()
        a = g.request_stay(day, 2, 2, "Alumni meet and stay")
        b = g.request_stay(day, 1, 4, "Big family visit")
        self._as("Warden")
        rooms = {r["label"]: r["guest_room_id"] for r in g.free_rooms(a)}
        self.assertIn("G1", rooms)
        self.assertEqual([r["label"] for r in g.free_rooms(b)], ["G3"])
        with self.assertRaises(ValidationError):
            g.approve(b, rooms["G1"])
        g.approve(a, rooms["G1"])
        self.assertNotIn("G1", [r["label"] for r in g.free_rooms(b)])
        with self.assertRaises(ValidationError):
            g.approve(a, rooms["G1"])
        with self.assertRaises(ValidationError):
            g.check_in(a)
        g.decline(b, "No room that week.")
        with self.assertRaises(ValidationError):
            g.check_out(a)
        self.assertGreaterEqual(len(g.list_stays(True)), 1)

    def test_login_and_ui(self):
        from app.services import auth_service
        from app.screens.main_window import MainWindow
        self.assertEqual(auth_service.authenticate("alumni", "alumni123", "Alumni")["role"], "Alumni")
        self._as("Alumni")
        win = MainWindow(show_splash=False)
        errors = []
        win.report_callback_exception = lambda *a: errors.append(a)
        try:
            for key in ("AlumniStays", "AlumniProfile"):
                win.screens[key].refresh()
            self._as("Warden")
            win.screens["GuestStays"].refresh()
        finally:
            win.destroy()
        self.assertEqual(errors, [])
