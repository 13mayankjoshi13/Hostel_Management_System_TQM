"""Batch 96: room change, lost and found, laundry."""
import os
import tempfile
import unittest


class TestStudentServices(unittest.TestCase):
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
        from app.services import allocation_service, room_service, student_service
        session.set_session("admin", "Administrator")
        self.r1 = room_service.add_room("B101", "Double", 2, 1, "Boys")
        self.r2 = room_service.add_room("B102", "Double", 2, 1, "Boys")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.sid2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        allocation_service.allocate_room(self.sid, self.r1)

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _as(self, role, sid=None):
        from app.utils import session
        session.set_session("u", role, sid)

    def test_room_change_flow(self):
        from app.services import roomchange_service as rc, allocation_service
        from app.utils.validation import ValidationError
        self._as("Student", self.sid2)
        with self.assertRaises(ValidationError):
            rc.request_change("Noisy corridor, cannot study")
        self._as("Student", self.sid)
        with self.assertRaises(ValidationError):
            rc.request_change("short")
        rid = rc.request_change("Noisy corridor, cannot study")
        with self.assertRaises(ValidationError):
            rc.request_change("Noisy corridor, cannot study")
        self._as("Warden")
        with self.assertRaises(ValidationError):
            rc.list_requests()
        self._as("Administrator")
        self.assertEqual(rc.pending_count(), 1)
        with self.assertRaises(ValidationError):
            rc.approve(rid, self.r1)
        with self.assertRaises(ValidationError):
            rc.reject(rid, "")
        rc.approve(rid, self.r2)
        active = {a["student_id"]: a["room_id"] for a in allocation_service.get_active_allocations()}
        self.assertEqual(active[self.sid], self.r2)
        with self.assertRaises(ValidationError):
            rc.approve(rid, self.r2)
        self._as("Student", self.sid)
        self.assertEqual(rc.my_requests()[0]["status"], "Approved")
        rid2 = rc.request_change("Want a quieter room again")
        rc.withdraw(rid2)
        self._as("Administrator")
        self.assertEqual(rc.pending_count(), 0)

    def test_full_room_keeps_old_bed(self):
        from app.services import roomchange_service as rc, allocation_service
        from app.utils.validation import ValidationError
        self._as("Administrator")
        allocation_service.allocate_room(self.sid2, self.r2)
        from app.services import student_service
        extra = student_service.add_student("Kabir Shah", "AB1003", "9876543203", "Male")
        allocation_service.allocate_room(extra, self.r2)
        self._as("Student", self.sid)
        rid = rc.request_change("Want to move in with friends")
        self._as("Administrator")
        with self.assertRaises(ValidationError):
            rc.approve(rid, self.r2)
        active = {a["student_id"]: a["room_id"] for a in allocation_service.get_active_allocations()}
        self.assertEqual(active[self.sid], self.r1)
        self.assertEqual(rc.pending_count(), 1)

    def test_lost_and_found(self):
        from app.services import lostfound_service as lf
        from app.utils.validation import ValidationError
        self._as("Security Staff")
        iid = lf.log_found("Black umbrella", "Mess hall")
        self._as("Student", self.sid)
        lf.report_lost("Blue water bottle", "Playground")
        view = lf.my_view()
        self.assertEqual(len(view["lost"]), 1)
        self.assertEqual(len(view["found"]), 1)
        self._as("Student", self.sid2)
        self.assertEqual(lf.my_view()["lost"], [])
        with self.assertRaises(ValidationError):
            lf.list_items()
        self._as("Security Staff")
        with self.assertRaises(ValidationError):
            lf.report_lost("Something", "Somewhere")
        lf.return_item(iid, self.sid)
        with self.assertRaises(ValidationError):
            lf.return_item(iid, self.sid)
        self.assertEqual(lf.open_count(), 1)
        lost_id = [i for i in lf.list_items() if i["kind"] == "Lost"][0]["item_id"]
        lf.close_item(lost_id)
        with self.assertRaises(ValidationError):
            lf.close_item(lost_id)
        self.assertEqual(lf.open_count(), 0)

    def test_laundry(self):
        from app.services import laundry_service as ld
        from app.utils.validation import ValidationError
        self._as("Warden")
        with self.assertRaises(ValidationError):
            ld.receive(self.sid, 5)
        self._as("Housekeeping Staff")
        for bad in (0, 31, "x"):
            with self.assertRaises(ValidationError):
                ld.receive(self.sid, bad)
        oid = ld.receive(self.sid, 6)
        self.assertEqual([ld.advance(oid) for _ in range(3)], ["Washing", "Ready", "Collected"])
        with self.assertRaises(ValidationError):
            ld.advance(oid)
        self.assertEqual(ld.list_orders(), [])
        self._as("Student", self.sid)
        self.assertEqual(ld.my_orders()[0]["status"], "Collected")
        self._as("Student", self.sid2)
        self.assertEqual(ld.my_orders(), [])

    def test_screens_have_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS
        for key, role in (("RoomChanges", "Administrator"), ("LostFound", "Security Staff"), ("Laundry", "Housekeeping Staff"), ("MyServices", "Student")):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], [role])


if __name__ == "__main__":
    unittest.main()
