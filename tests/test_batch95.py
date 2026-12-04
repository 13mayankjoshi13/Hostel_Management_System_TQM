"""Batch 95: specialist work orders, patrol, incidents and stock registers."""
import os
import tempfile
import unittest


class TestSpecialists(unittest.TestCase):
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

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def _as(self, role):
        from app.utils import session
        session.set_session("u", role)

    def test_registers_are_role_exclusive(self):
        from app.services import stock_service as s, workshop_service as w, patrol_service as p
        from app.utils.validation import ValidationError
        owners = {"Parts": "Maintenance Staff", "Supplies": "Housekeeping Staff", "Mess": "Mess Staff"}
        for area, owner in owners.items():
            for role in ("Warden", "Administrator", "Staff", "Accountant", "Super Admin") + tuple(r for r in owners.values() if r != owner):
                self._as(role)
                with self.assertRaises(ValidationError):
                    s.list_items(area)
            self._as(owner)
            s.list_items(area)
        self._as("Security Staff")
        with self.assertRaises(ValidationError):
            w.summary()
        self._as("Maintenance Staff")
        with self.assertRaises(ValidationError):
            p.summary()

    def test_stock_rules(self):
        from app.services import stock_service as s
        from app.utils.validation import ValidationError
        self._as("Mess Staff")
        rice = s.add_item("Mess", "Rice", "kg", 10, 5)
        with self.assertRaises(ValidationError):
            s.add_item("Mess", "Rice", "kg", 1, 1)
        s.use("Mess", rice, 6)
        self.assertTrue(s.list_items("Mess")[0]["low"])
        with self.assertRaises(ValidationError):
            s.use("Mess", rice, 50)
        with self.assertRaises(ValidationError):
            s.use("Mess", rice, 0)
        with self.assertRaises(ValidationError):
            s.use("Mess", rice, "abc")
        s.receive("Mess", rice, 20, "1500", "Weekly purchase")
        self.assertEqual(s.list_items("Mess")[0]["quantity"], 24)
        self.assertEqual(s.month_spend_paise("Mess"), 150000)
        self._as("Housekeeping Staff")
        soap = s.add_item("Supplies", "Soap", "pcs", 5, 2)
        self._as("Mess Staff")
        with self.assertRaises(ValidationError):
            s.use("Mess", soap, 1)

    def test_work_orders_use_parts(self):
        from app.services import stock_service as s, workshop_service as w
        from app.utils.validation import ValidationError
        self._as("Maintenance Staff")
        bulb = s.add_item("Parts", "Bulb", "pcs", 5, 2)
        low = w.create_order("Block A", "Replace corridor bulb", "Low")
        urgent = w.create_order("Block B", "Burst pipe", "Urgent")
        self.assertEqual(w.list_orders()[0]["order_id"], urgent)
        with self.assertRaises(ValidationError):
            w.create_order("Block A", "Something", "Whenever")
        w.start(low)
        with self.assertRaises(ValidationError):
            w.start(low)
        with self.assertRaises(ValidationError):
            w.complete(low, bulb, 99)
        self.assertEqual(w.list_orders(open_only=True)[1]["status"], "In Progress")
        w.complete(low, bulb, 2)
        self.assertEqual(s.list_items("Parts")[0]["quantity"], 3)
        with self.assertRaises(ValidationError):
            w.complete(low)
        self.assertEqual(w.summary(), {"open": 1, "urgent": 1})

    def test_patrol_and_incidents(self):
        from app.services import patrol_service as p
        from app.utils.validation import ValidationError
        self._as("Security Staff")
        self.assertEqual(p.summary()["checkpoints_left"], len(p.CHECKPOINTS))
        p.log_round("Main gate", "All clear")
        with self.assertRaises(ValidationError):
            p.log_round("Parking", "Issue found", "")
        with self.assertRaises(ValidationError):
            p.log_round("Moon", "All clear")
        p.log_round("Parking", "Issue found", "Door of store room open")
        self.assertEqual(p.summary()["checkpoints_left"], len(p.CHECKPOINTS) - 2)
        iid = p.report_incident("Parking", "Serious", "Store room door found open at night")
        self.assertEqual(p.summary()["open_incidents"], 1)
        with self.assertRaises(ValidationError):
            p.resolve_incident(iid, "")
        p.resolve_incident(iid, "Locked and key handed to warden")
        with self.assertRaises(ValidationError):
            p.resolve_incident(iid, "Again done")
        self.assertEqual(p.summary()["open_incidents"], 0)

    def test_screens_have_one_owner(self):
        from app.screens.main_window import ROLE_SCREENS
        for key, role in (("WorkOrders", "Maintenance Staff"), ("Parts", "Maintenance Staff"), ("Patrol", "Security Staff"),
                          ("Incidents", "Security Staff"), ("Supplies", "Housekeeping Staff"), ("MessStock", "Mess Staff")):
            self.assertEqual([r for r, s in ROLE_SCREENS.items() if key in s], [role])


if __name__ == "__main__":
    unittest.main()
