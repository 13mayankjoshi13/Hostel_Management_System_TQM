"""Batch 91: the Warden's discipline, inspection and welfare tools."""
import os
import tempfile
import unittest
from datetime import date, timedelta


class TestCare(unittest.TestCase):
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
        self.room = room_service.add_room("B101", "Double", 2, 1, "Boys")
        session.set_session("w", "Warden")
        self.sid = student_service.add_student("Arjun Rao", "AB1001", "9876543201", "Male")
        allocation_service.allocate_room(self.sid, self.room)

    def tearDown(self):
        import app.config as config
        import app.database.db as db_module
        import app.utils.logging_service as ls
        from app.utils import session
        session.clear_session()
        config.DATABASE_PATH, db_module.DATABASE_PATH, ls.ERROR_LOG_CSV, ls.AUDIT_LOG_CSV = self._orig

    def test_only_the_warden_can_use_care_tools(self):
        from app.services import care_service
        from app.utils import session
        from app.utils.validation import ValidationError
        for role in ("Super Admin", "Administrator", "Staff", "Student", "Security Staff"):
            session.set_session("x", role)
            for call in (care_service.list_cases, care_service.list_notes, care_service.list_inspections, care_service.summary):
                with self.assertRaises(ValidationError):
                    call()

    def test_discipline_case_lifecycle(self):
        from app.services import care_service as c
        from app.utils.validation import ValidationError
        with self.assertRaises(ValidationError):
            c.open_case(self.sid, "Other", "Minor", "no")
        with self.assertRaises(ValidationError):
            c.open_case(self.sid, "Nope", "Minor", "Loud music at night")
        cid = c.open_case(self.sid, "Noise or disturbance", "Serious", "Loud music at night")
        self.assertEqual(c.summary()["open_cases"], 1)
        self.assertEqual(c.summary()["serious_open"], 1)
        with self.assertRaises(ValidationError):
            c.close_case(cid, "Hug")
        c.close_case(cid, "Written warning")
        with self.assertRaises(ValidationError):
            c.close_case(cid, "Written warning")
        row = c.list_cases()[0]
        self.assertEqual((row["status"], row["action_taken"], row["total_for_student"]), ("Closed", "Written warning", 1))
        self.assertEqual(c.list_cases(open_only=True), [])

    def test_inspections_and_overdue_rooms(self):
        from app.services import care_service as c
        from app.utils.validation import ValidationError
        today = date.today().isoformat()
        self.assertEqual([r["room_number"] for r in c.rooms_not_inspected()], ["B101"])
        with self.assertRaises(ValidationError):
            c.record_inspection(self.room, today, 9, "", "Pass")
        with self.assertRaises(ValidationError):
            c.record_inspection(self.room, today, 3, "", "Fail")
        with self.assertRaises(ValidationError):
            c.record_inspection(self.room, (date.today() + timedelta(days=1)).isoformat(), 3, "", "Pass")
        c.record_inspection(self.room, today, 4, "", "Pass")
        self.assertEqual(c.rooms_not_inspected(), [])
        self.assertEqual(c.list_inspections()[0]["room_number"], "B101")

    def test_welfare_followups(self):
        from app.services import care_service as c
        from app.utils.validation import ValidationError
        with self.assertRaises(ValidationError):
            c.add_note(self.sid, "Needs a check in", "31-12-2026")
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        nid = c.add_note(self.sid, "Missed meals this week", yesterday)
        c.add_note(self.sid, "Homesick, call parents", "")
        self.assertEqual(c.summary()["followups_due"], 1)
        self.assertTrue(c.list_notes()[0]["due"])
        c.mark_note_done(nid)
        self.assertEqual(c.summary()["followups_due"], 0)
        self.assertEqual(len(c.list_notes(open_only=True)), 1)


if __name__ == "__main__":
    unittest.main()
