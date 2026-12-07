"""Batch 100: student complaints become Maintenance work orders and close with them."""
import os
import tempfile
import unittest


class TestComplaintToWorkOrder(unittest.TestCase):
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
        from app.services import allocation_service, room_service, student_service, complaint_service
        session.set_session("admin", "Administrator")
        room = room_service.add_room("B101", "Double", 2, 1, "Boys")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(self.sid, room)
        self.tap = complaint_service.create_complaint(self.sid, "Maintenance", "The tap in the washroom is leaking all night")
        self.food = complaint_service.create_complaint(self.sid, "Food", "The dinner was cold and the rice was undercooked")

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _as(self, role):
        from app.utils import session
        session.set_session("maint_staff", role)

    def _complaint(self, cid):
        from app.services import complaint_service
        self._as("Warden")
        return [c for c in complaint_service.get_all_complaints() if c["complaint_id"] == cid][0]

    def test_queue_only_for_maintenance(self):
        from app.services import workshop_service as w
        from app.utils.validation import ValidationError
        for role in ("Warden", "Housekeeping Staff", "Mess Staff", "Administrator"):
            self._as(role)
            with self.assertRaises(ValidationError):
                w.complaint_queue()
        self._as("Maintenance Staff")
        queue = w.complaint_queue()
        self.assertEqual([(c["complaint_id"], c["room_number"]) for c in queue], [(self.tap, "B101")])

    def test_complaint_becomes_order_and_resolves_with_it(self):
        from app.services import workshop_service as w, stock_service as s
        from app.utils.validation import ValidationError
        self._as("Maintenance Staff")
        part = s.add_item("Parts", "Tap washer", "pcs", 5, 2)
        with self.assertRaises(ValidationError):
            w.create_from_complaint(self.food, "High")
        with self.assertRaises(ValidationError):
            w.create_from_complaint(self.tap, "Whenever")
        oid = w.create_from_complaint(self.tap, "High")
        self.assertEqual(w.complaint_queue(), [])
        with self.assertRaises(ValidationError):
            w.create_from_complaint(self.tap, "High")
        order = [o for o in w.list_orders() if o["order_id"] == oid][0]
        self.assertEqual((order["location"], order["complaint_id"], order["priority"]), ("B101", self.tap, "High"))
        self.assertEqual(self._complaint(self.tap)["status"], "Assigned")
        self._as("Maintenance Staff")
        w.complete(oid, part, 1)
        done = self._complaint(self.tap)
        self.assertEqual(done["status"], "Resolved")
        self.assertIn(f"work order #{oid}", done["resolution_notes"])
        self.assertEqual(self._complaint(self.food)["status"], "Open")

    def test_order_closes_even_if_complaint_was_resolved_elsewhere(self):
        from app.services import workshop_service as w, complaint_service
        self._as("Maintenance Staff")
        oid = w.create_from_complaint(self.tap, "Low")
        self._as("Warden")
        complaint_service.resolve_complaint(self.tap, "Fixed by the plumber on Duty")
        self._as("Maintenance Staff")
        w.complete(oid)
        self.assertEqual([o["status"] for o in w.list_orders() if o["order_id"] == oid], ["Done"])


if __name__ == "__main__":
    unittest.main()
