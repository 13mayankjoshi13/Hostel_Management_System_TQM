# Batch 105 commit plan: Maintenance closes complaints through work orders

1. `git add app/services/complaint_service.py` then `git commit -m "Block direct complaint resolution by Maintenance Staff"`
2. `git add app/services/workshop_service.py` then `git commit -m "Resolve linked complaint via work order completion"`
3. `git add app/screens/duty_screen.py` then `git commit -m "Hide Resolve button for Maintenance Staff on Duty"`
4. `git add tests/test_batch100.py` then `git commit -m "Update batch 100 test for Maintenance resolve rule"`
5. `git add tests/test_batch105.py` then `git commit -m "Add batch 105 maintenance resolve tests"`
6. `git add docs/ROLES.md` then `git commit -m "Document maintenance complaint rule in ROLES.md"`
