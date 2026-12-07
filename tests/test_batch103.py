"""Batch 103: Security checks in pre-approved visitors."""
import os
import tempfile
import unittest
from datetime import date


class TestExpectedVisitors(unittest.TestCase):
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
        from app.services import student_service, room_service, allocation_service, frontdesk_service
        session.set_session("admin", "Administrator")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(self.sid, room_service.add_room("R1", "Single", 1, 1))
        session.set_session("staff", "Staff")
        self.a1 = frontdesk_service.pre_approve(self.sid, "Mohan Rao", "Parent", date.today().isoformat(), "Meeting")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_check_in(self):
        from app.utils import session
        from app.services import visitor_service as v
        from app.utils.validation import ValidationError
        session.set_session("sec", "Security Staff")
        self.assertEqual([r["visitor_name"] for r in v.expected_today()], ["Mohan Rao"])
        vid = v.check_in_expected(self.a1)
        self.assertEqual(v.inside_count(), 1)
        self.assertEqual(v.expected_today(), [])
        with self.assertRaises(ValidationError):
            v.check_in_expected(self.a1)
        v.check_out(vid)

    def test_guards(self):
        from app.utils import session
        from app.services import visitor_service as v
        for role in ("Staff", "Warden", "Student", "Parent"):
            session.set_session("u", role, self.sid)
            with self.assertRaises(Exception):
                v.expected_today()
            with self.assertRaises(Exception):
                v.check_in_expected(self.a1)

    def test_cancelled_not_expected(self):
        from app.utils import session
        from app.services import visitor_service as v, frontdesk_service
        frontdesk_service.cancel_preapproval(self.a1)
        session.set_session("sec", "Security Staff")
        self.assertEqual(v.expected_today(), [])


if __name__ == "__main__":
    unittest.main()
