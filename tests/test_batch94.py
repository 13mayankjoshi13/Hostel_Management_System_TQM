"""Batch 94: Staff front desk."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestFrontDesk(unittest.TestCase):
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
        from app.services import student_service
        session.set_session("admin", "Administrator")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.sid2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        session.set_session("desk", "Staff")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _day(self, n):
        return (date.today() + timedelta(days=n)).isoformat()

    def test_only_staff_use_the_desk(self):
        from app.services import frontdesk_service as f
        from app.utils import session
        from app.utils.validation import ValidationError
        for role in ("Warden", "Administrator", "Accountant", "Super Admin", "Security Staff"):
            session.set_session("x", role)
            for call in (f.summary, lambda: f.log_parcel(self.sid, "Courier", "Box"), lambda: f.raise_request(f.KINDS[0], "Bank", self.sid)):
                with self.assertRaises(ValidationError):
                    call()

    def test_parcels(self):
        from app.services import frontdesk_service as f
        from app.utils.validation import ValidationError
        pid = f.log_parcel(self.sid, "Amazon", "Brown box")
        self.assertEqual(f.summary()["parcels_waiting"], 1)
        f.collect_parcel(pid)
        with self.assertRaises(ValidationError):
            f.collect_parcel(pid)
        self.assertEqual(f.summary()["parcels_waiting"], 0)
        self.assertEqual(len(f.list_parcels()), 1)
        with self.assertRaises(ValidationError):
            f.log_parcel(9999, "Amazon", "Box")

    def test_request_workflow(self):
        from app.services import frontdesk_service as f
        from app.utils.validation import ValidationError
        rid = f.raise_request(f.KINDS[0], "Bank account opening", self.sid)
        with self.assertRaises(ValidationError):
            f.raise_request(f.KINDS[0], "Again please", self.sid)
        with self.assertRaises(ValidationError):
            f.update_request(rid, "Rejected", "")
        f.update_request(rid, "Ready")
        f.update_request(rid, "Issued", "Collected from desk")
        with self.assertRaises(ValidationError):
            f.update_request(rid, "Ready")
        self.assertEqual(f.summary()["requests_open"], 0)
        rid2 = f.raise_request(f.KINDS[1], "Internship", self.sid)
        f.update_request(rid2, "Rejected", "Fees pending")
        self.assertEqual(f.list_requests()[0]["status"], "Rejected")
        with self.assertRaises(ValidationError):
            f.raise_request("Passport", "Travel", self.sid)

    def test_visitor_preapproval(self):
        from app.services import frontdesk_service as f
        from app.utils.validation import ValidationError
        aid = f.pre_approve(self.sid, "Rakesh Rao", "Parent", self._day(0), "Weekend visit")
        self.assertEqual(f.summary()["visitors_today"], 1)
        f.cancel_preapproval(aid)
        with self.assertRaises(ValidationError):
            f.cancel_preapproval(aid)
        self.assertEqual(f.summary()["visitors_upcoming"], 0)
        with self.assertRaises(ValidationError):
            f.pre_approve(self.sid, "Rakesh Rao", "Parent", self._day(-1), "Past visit")
        with self.assertRaises(ValidationError):
            f.pre_approve(self.sid, "Rakesh Rao", "Parent", self._day(90), "Too far")
        with self.assertRaises(ValidationError):
            f.pre_approve(self.sid, "Rakesh Rao", "Neighbour", self._day(1), "Bad relation")

    def test_student_sees_only_own_items(self):
        from app.services import frontdesk_service as f
        from app.utils import session
        from app.utils.validation import ValidationError
        f.log_parcel(self.sid, "Amazon", "Brown box")
        f.log_parcel(self.sid2, "Flipkart", "Small bag")
        f.pre_approve(self.sid2, "Mohan Patel", "Parent", self._day(1), "Visit")
        session.set_session("arjun", "Student", self.sid)
        rid = f.raise_request(f.KINDS[3], "Lost card")
        mine = f.my_desk()
        self.assertEqual([p["sender"] for p in mine["parcels"]], ["Amazon"])
        self.assertEqual(mine["visitors"], [])
        self.assertEqual([r["request_id"] for r in mine["requests"]], [rid])
        with self.assertRaises(ValidationError):
            f.list_parcels()
        with self.assertRaises(ValidationError):
            f.update_request(rid, "Issued")
        session.set_session("desk", "Staff")
        with self.assertRaises(ValidationError):
            f.my_desk()

    def test_screens_have_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS
        for key, role in (("Parcels", "Staff"), ("DeskRequests", "Staff"), ("Expected", "Staff"), ("MyDesk", "Student")):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], [role])


if __name__ == "__main__":
    unittest.main()
