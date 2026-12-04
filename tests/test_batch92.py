"""Batch 92: the Accountant role."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestFinance(unittest.TestCase):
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
        room = room_service.add_room("B101", "Double", 2, 1, "Boys")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        self.sid2 = student_service.add_student("Dev Patel", "AB1002", "9876543202", "Male")
        allocation_service.allocate_room(self.sid, room)
        self.room = room
        session.set_session("acc", "Accountant")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_money_tools_belong_to_the_accountant(self):
        from app.services import finance_service as f, fine_service
        from app.utils import session
        from app.utils.validation import ValidationError
        for role in ("Super Admin", "Administrator", "Warden", "Staff", "Student", "Mess Staff"):
            session.set_session("x", role)
            for call in (f.list_charges, f.dues, f.list_deposits, f.summary, fine_service.get_all_fines):
                with self.assertRaises(ValidationError):
                    call()

    def test_charge_payment_and_receipt(self):
        from app.services import finance_service as f
        from app.utils.validation import ValidationError
        due = (date.today() + timedelta(days=5)).isoformat()
        with self.assertRaises(ValidationError):
            f.raise_charge(self.sid, "Nope", 1000, due)
        with self.assertRaises(ValidationError):
            f.raise_charge(self.sid, "Mess fee", "12.345", due)
        with self.assertRaises(ValidationError):
            f.raise_charge(self.sid, "Mess fee", 1000, "05/12/2026")
        cid = f.raise_charge(self.sid, "Mess fee", "1800.50", due)
        with self.assertRaises(ValidationError):
            f.record_payment(cid, "UPI", "")
        receipt = f.record_payment(cid, "UPI", "UPI123456")
        self.assertTrue(receipt.startswith("FEE-"))
        with self.assertRaises(ValidationError):
            f.record_payment(cid, "Cash")
        with self.assertRaises(ValidationError):
            f.waive_charge(cid)
        self.assertEqual(f.list_charges("Paid")[0]["amount_paise"], 180050)

    def test_bulk_charge_only_for_hostellers_and_not_twice(self):
        from app.services import finance_service as f
        from app.utils.validation import ValidationError
        due = date.today().isoformat()
        self.assertEqual(f.raise_for_hostellers("Hostel rent", 4500, due), 1)
        with self.assertRaises(ValidationError):
            f.raise_for_hostellers("Hostel rent", 4500, due)
        self.assertEqual(len(f.list_charges()), 1)

    def test_dues_follow_up_and_summary(self):
        from app.services import finance_service as f, fine_service
        from app.utils.validation import ValidationError
        old = (date.today() - timedelta(days=20)).isoformat()
        f.raise_charge(self.sid, "Hostel rent", 4500, old)
        fine_service.issue_fine(self.sid, 250, "Late return")
        d = f.dues()
        self.assertEqual(len(d), 1)
        self.assertEqual((d[0]["fees_due"], d[0]["fines_due"], d[0]["days_overdue"]), (450000, 25000, 20))
        with self.assertRaises(ValidationError):
            f.log_followup(self.sid, "no")
        f.log_followup(self.sid, "Called parent, will pay Friday")
        self.assertEqual(f.dues()[0]["followups"], 1)
        self.assertIn("Called parent", f.followups(self.sid)[0]["note"])
        s = f.summary()
        self.assertEqual((s["outstanding"], s["overdue_students"]), (475000, 1))
        f.record_payment(f.list_charges()[0]["charge_id"], "Cash")
        self.assertEqual(f.summary()["collected_today"], 450000)
        self.assertEqual(f.recent_payments()[0]["what"], "Hostel rent")

    def test_deposit_rules(self):
        from app.services import allocation_service, finance_service as f
        from app.utils import session
        from app.utils.validation import ValidationError
        f.receive_deposit(self.sid, 5000, date.today().isoformat())
        with self.assertRaises(ValidationError):
            f.receive_deposit(self.sid, 5000, date.today().isoformat())
        with self.assertRaises(ValidationError):
            f.refund_deposit(self.sid)  # still has a room
        session.set_session("admin", "Administrator")
        alloc = [a for a in allocation_service.get_active_allocations() if a["student_id"] == self.sid][0]
        allocation_service.release_allocation(alloc["allocation_id"])
        session.set_session("acc", "Accountant")
        f.raise_charge(self.sid, "Electricity", 350, date.today().isoformat())
        with self.assertRaises(ValidationError):
            f.refund_deposit(self.sid)  # owes money
        f.record_payment(f.list_charges()[0]["charge_id"], "Cash")
        self.assertEqual(f.refund_deposit(self.sid), 500000)
        with self.assertRaises(ValidationError):
            f.refund_deposit(self.sid)
        self.assertEqual(f.list_deposits()[0]["status"], "Refunded")

    def test_accountant_account_and_login_panel(self):
        from app.services import auth_service
        from app.utils import session
        session.set_session("root", "Super Admin")
        auth_service.create_user("acc1", "Strong#Pass9", "Accountant")
        session.clear_session()
        result = auth_service.authenticate("acc1", "Strong#Pass9", "Staff")
        self.assertEqual(result["role"], "Accountant")


if __name__ == "__main__":
    unittest.main()
