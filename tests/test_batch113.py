"""Batch 113: digital student ID card and lost and found demo data."""
import os
import tempfile
import tkinter as tk
import unittest


class TestIdCard(unittest.TestCase):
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
        session.set_session("u", role, sid)

    def test_card_is_unique_and_stable(self):
        from app.services import id_card_service as c
        self._as("Student", self.sid)
        a = c.my_card()
        self.assertEqual(a["token"], c.my_card()["token"])
        self.assertTrue(a["token"].startswith("TQM-"))
        self.assertTrue(a["room_number"] and a["block"] and a["registration_number"])
        self.assertEqual(a["status"], "In hostel")
        self._as("Warden")
        self.assertNotEqual(c.card_for(self.other)["token"], a["token"])

    def test_verify_by_qr_and_registration(self):
        from app.services import id_card_service as c
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        card = c.my_card()
        self._as("Security Staff")
        r = c.verify(card["token"])
        self.assertTrue(r["valid"] and r["by_qr"])
        self.assertEqual(c.verify(card["registration_number"].lower())["student_id"], self.sid)
        for bad in ("TQM-nonsense", "ab"):
            with self.assertRaises(ValidationError):
                c.verify(bad)

    def test_reissue_invalidates_old_qr(self):
        from app.services import id_card_service as c
        from app.utils.validation import ValidationError
        self._as("Student", self.sid)
        old = c.my_card()["token"]
        self._as("Warden")
        new = c.reissue(self.sid)["token"]
        self.assertNotEqual(old, new)
        self._as("Security Staff")
        with self.assertRaises(ValidationError):
            c.verify(old)
        self.assertTrue(c.verify(new)["valid"])

    def test_status_when_no_room(self):
        from app.services import id_card_service as c, allocation_service
        from app.database.db import get_connection
        conn = get_connection()
        aid = conn.execute("SELECT allocation_id FROM allocations WHERE student_id = ? AND status = 'Active'", (self.other,)).fetchone()[0]
        conn.close()
        self._as("Warden")
        allocation_service.release_allocation(aid)
        card = c.card_for(self.other)
        self.assertEqual((card["status"], card["valid"]), ("No room", False))

    def test_guards(self):
        from app.services import id_card_service as c
        for role in ("Staff", "Security Staff", "Parent", "Mess Staff", "Accountant", "Student"):
            self._as(role, self.sid)
            with self.assertRaises(Exception):
                c.card_for(self.other)
            with self.assertRaises(Exception):
                c.reissue(self.other)
        for role in ("Warden", "Administrator", "Student", "Parent"):
            self._as(role, self.sid)
            with self.assertRaises(Exception):
                c.verify("TQM-whatever")
        self._as("Warden")
        with self.assertRaises(Exception):
            c.my_card()
        from app.screens.main_window import ROLE_SCREENS
        self.assertEqual([r for r, v in ROLE_SCREENS.items() if "IDCheck" in v], ["Security Staff"])

    def test_lost_and_found_seed(self):
        from app.services import lostfound_service as lf
        self._as("Student", self.sid)
        view = lf.my_view()
        self.assertGreaterEqual(len(view["found"]), 5)
        self.assertGreaterEqual(len(view["lost"]), 2)
        self._as("Security Staff")
        self.assertGreaterEqual(len(lf.list_items(False)), 8)

    def test_screens_render_with_qr(self):
        import app.theme as theme
        from app.screens.student_home_screen import StudentHomeScreen
        from app.screens.id_verify_screen import IdVerifyScreen
        from app.screens.student_profile_dialog import open_student_profile
        from app.services import id_card_service as c
        root = tk.Tk()
        try:
            fonts = theme.get_fonts()
            self._as("Student", self.sid)
            token = c.my_card()["token"]
            home = StudentHomeScreen(root, fonts)
            home.refresh()
            self._as("Security Staff")
            v = IdVerifyScreen(root, fonts)
            v.code.set(token)
            v.on_verify()
            self.assertEqual(v.verdict.cget("text"), "VALID")
            v.code.set("TQM-bad-code")
            v.on_verify()
            self.assertTrue(v.verdict.cget("text").startswith("NOT VALID"))
            self._as("Warden")
            dlg = open_student_profile(root, self.sid)
            self.assertIsNotNone(dlg)
            dlg.destroy()
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
