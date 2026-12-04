
## Batch 91: Warden-only tools
- care_service (Warden role only): open_case/close_case/list_cases, record_inspection/list_inspections/rooms_not_inspected, add_note/mark_note_done/list_notes, summary.
- Tables discipline_cases, room_inspections, welfare_notes (db.py). Screens: Discipline, Inspections, Welfare; Warden nav, dashboard KPIs (Open cases, Follow-ups due) and Welfare badge.
- Seed: one case, one overdue welfare note, one inspection.
- Tests: 362 pass (tests/test_batch91.py, 4 tests).
- Next: Batch 92 Accountant role.
