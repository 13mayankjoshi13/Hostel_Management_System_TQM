"""Batch 107: meal skip cutoff and visitor no-show tracking."""
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from unittest import mock


class TestBatch107(unittest.TestCase):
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
        from app.services import student_service, room_service, allocation_service
        session.set_session("admin", "Administrator")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(self.sid, room_service.add_room("R1", "Single", 1, 1))

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_cutoff(self):
        from app.utils import session
        from app.services import mess_service as m
        from app.utils.validation import ValidationError
        session.set_session("stu", "Student", self.sid)
        today = date.today().isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        with mock.patch.object(m, "datetime") as dt:
            dt.now.return_value = datetime(2026, 1, 1, 11, 0)
            dt.strptime = datetime.strptime
            m.opt_out(today, "Dinner")
            with self.assertRaises(ValidationError):
                m.opt_out(today, "Lunch")
            m.opt_out(tomorrow, "Lunch")
        self.assertEqual(len(m.my_opt_outs()), 2)

    def test_no_show(self):
        from app.utils import session
        from app.services import frontdesk_service as f
        from app.database.db import get_connection
        session.set_session("staff", "Staff")
        a = f.pre_approve(self.sid, "Mohan Rao", "Parent", date.today().isoformat(), "Meeting")
        b = f.pre_approve(self.sid, "Sita Rao", "Parent", date.today().isoformat(), "Meeting")
        c = f.pre_approve(self.sid, "Ravi Rao", "Relative", date.today().isoformat(), "Meeting")
        f.cancel_preapproval(c)
        session.set_session("sec", "Security Staff")
        from app.services import visitor_service
        visitor_service.check_in_expected(a)
        conn = get_connection(); conn.execute("UPDATE visitor_preapprovals SET visit_date = date('now','localtime','-1 day')"); conn.commit(); conn.close()
        session.set_session("staff", "Staff")
        out = {r["visitor_name"]: r["outcome"] for r in f.recent_outcomes()}
        self.assertEqual(out, {"Mohan Rao": "Arrived", "Sita Rao": "No-show", "Ravi Rao": "Cancelled"})
        self.assertEqual(f.list_preapprovals(), [])
        session.set_session("war", "Warden")
        with self.assertRaises(Exception):
            f.recent_outcomes()


if __name__ == "__main__":
    unittest.main()
