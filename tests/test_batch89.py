"""Batch 89: Super Admin security centre and backups, Administrator reports."""
import os
import tempfile
import unittest


class TestBatch89(unittest.TestCase):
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
        from app.services import auth_service
        session.set_session("root", "Super Admin")
        auth_service.create_user("root", "Strong#Pass1", "Super Admin")
        auth_service.create_user("clerk", "Strong#Pass2", "Staff")
        auth_service.create_user("boss", "Strong#Pass3", "Administrator")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def uid(self, name):
        from app.services import security_service
        return next(a["user_id"] for a in security_service.list_accounts() if a["username"] == name)

    def test_only_super_admin_uses_security_and_backup(self):
        from app.utils import session
        from app.services import security_service, backup_service
        from app.utils.validation import ValidationError
        for role in ("Administrator", "Warden", "Staff", "Student", "Mess Staff"):
            session.set_session("x", role)
            with self.assertRaises(ValidationError):
                security_service.list_accounts()
            with self.assertRaises(ValidationError):
                backup_service.create_backup()

    def test_disable_blocks_login_and_unlock(self):
        from app.services import auth_service, security_service
        from app.utils import session
        from app.utils.validation import ValidationError
        security_service.set_enabled(self.uid("clerk"), False)
        with self.assertRaises(ValidationError) as cm:
            auth_service.authenticate("clerk", "Strong#Pass2", "Staff")
        self.assertIn("disabled", str(cm.exception))
        security_service.set_enabled(self.uid("clerk"), True)
        for _ in range(5):
            with self.assertRaises(ValidationError):
                auth_service.authenticate("clerk", "wrong", "Staff")
        session.set_session("root", "Super Admin")
        self.assertTrue(next(a for a in security_service.list_accounts() if a["username"] == "clerk")["locked"])
        security_service.unlock(self.uid("clerk"))
        auth_service.authenticate("clerk", "Strong#Pass2", "Staff")

    def test_cannot_disable_self_or_last_super_admin(self):
        from app.services import security_service
        from app.utils.validation import ValidationError
        with self.assertRaises(ValidationError):
            security_service.set_enabled(self.uid("root"), False)

    def test_force_reset_requires_change(self):
        from app.services import auth_service, security_service
        from app.utils import session
        temp = security_service.force_reset(self.uid("clerk"))
        session.clear_session()
        result = auth_service.authenticate("clerk", temp, "Staff")
        self.assertTrue(result["must_change_password"])

    def test_security_events_listed(self):
        from app.services import auth_service, security_service
        from app.utils import session
        from app.utils.validation import ValidationError
        with self.assertRaises(ValidationError):
            auth_service.authenticate("clerk", "bad", "Staff")
        session.set_session("root", "Super Admin")
        self.assertTrue(any(e["action"] == "LoginFailed" for e in security_service.recent_events()))
        self.assertGreaterEqual(security_service.summary()["failed_logins"], 1)

    def test_backup_restore_roundtrip(self):
        from app.services import backup_service, student_service
        from app.database.db import get_connection
        self.assertTrue(backup_service.verify())
        name = backup_service.create_backup("Before Test!")
        self.assertIn(name, [b["name"] for b in backup_service.list_backups()])
        with get_connection() as conn:
            conn.execute("INSERT INTO students (name, registration_number) VALUES ('Temp Kid', 'ZZ9999')")
        safety = backup_service.restore_backup(name)
        conn = get_connection()
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM students WHERE registration_number='ZZ9999'").fetchone()[0], 0)
        finally:
            conn.close()
        self.assertIn(safety, [b["name"] for b in backup_service.list_backups()])
        from app.utils.validation import ValidationError
        with self.assertRaises(ValidationError):
            backup_service.restore_backup("../../etc/passwd")

    def test_reports(self):
        from app.services import report_service
        from app.utils import session
        from app.utils.validation import ValidationError
        from app.database.db import get_connection
        with get_connection() as conn:
            conn.execute("INSERT INTO students (name, registration_number) VALUES ('A B', 'AB1')")
            conn.execute("INSERT INTO fines (student_id, amount_paise, reason) VALUES (1, 25000, 'Late')")
            conn.execute("INSERT INTO complaints (student_id, category, description) VALUES (1, 'Food', 'cold meal here')")
        for name in report_service.REPORTS:
            cols, rows = report_service.build(name)
            path = os.path.join(self.tmp, "r.csv")
            self.assertEqual(report_service.export_csv(name, path), len(rows))
        self.assertEqual(report_service.fee_dues()[0]["amount_due"], 250.0)
        self.assertEqual(report_service.complaint_performance()[0]["pending"], 1)
        session.set_session("w", "Warden")
        with self.assertRaises(ValidationError):
            report_service.fee_dues()


if __name__ == "__main__":
    unittest.main()
