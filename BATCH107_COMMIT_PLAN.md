# Batch 107 commit plan: Meal skip cutoff and visitor no-shows

1. `git add app/services/mess_service.py` then `git commit -m "Add same-day cutoff hours for skipping meals"`
2. `git add app/services/frontdesk_service.py` then `git commit -m "Add recent_outcomes with Arrived, No-show and Cancelled"`
3. `git add app/screens/expected_visitors_screen.py` then `git commit -m "Show last 7 days of visitor outcomes on Expected Visitors"`
4. `git add tests/test_batch104.py` then `git commit -m "Make batch 104 tests independent of the time of day"`
5. `git add tests/test_batch107.py` then `git commit -m "Add batch 107 cutoff and no-show tests"`
6. `git add docs/ROLES.md` then `git commit -m "Document meal cutoff and visitor no-shows in ROLES.md"`
