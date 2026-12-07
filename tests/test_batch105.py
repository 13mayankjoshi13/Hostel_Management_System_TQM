"""Batch 105: Maintenance complaints close only through work orders."""
import os
import tempfile
import unittest


class TestMaintenanceResolve(unittest.TestCase):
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
        from app.services import student_service, room_service, allocation_service, complaint_service
        session.set_session("admin", "Administrator")
        sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(sid, room_service.add_room("R1", "Single", 1, 1))
        session.set_session("stu", "Student", sid)
        self.cid = complaint_service.create_complaint(sid, "Maintenance", "Tap is leaking in the room")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_direct_resolve_blocked_but_order_closes(self):
        from app.utils import session
        from app.services import complaint_service, workshop_service as w
        from app.utils.validation import ValidationError
        session.set_session("maint", "Maintenance Staff")
        with self.assertRaises(ValidationError):
            complaint_service.resolve_complaint(self.cid, "Fixed the tap")
        oid = w.create_from_complaint(self.cid, "Low")
        w.complete(oid)
        session.set_session("war", "Warden")
        row = next(c for c in complaint_service.get_all_complaints() if c["complaint_id"] == self.cid)
        self.assertEqual(row["status"], "Resolved")

    def test_warden_can_still_resolve(self):
        from app.utils import session
        from app.services import complaint_service
        session.set_session("war", "Warden")
        complaint_service.resolve_complaint(self.cid, "Plumber visited")


if __name__ == "__main__":
    unittest.main()
