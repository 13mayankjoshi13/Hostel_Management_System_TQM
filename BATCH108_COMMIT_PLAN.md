# Batch 108 commit plan: Room checkout and clearance

1. `git add app/database/db.py` then `git commit -m "Add checkouts table"`
2. `git add app/services/checkout_service.py` then `git commit -m "Add checkout service: student request, Accountant dues clearance, Warden completion"`
3. `git add app/screens/checkouts_screen.py` then `git commit -m "Add Warden Checkouts screen"`
4. `git add app/screens/dues_screen.py` then `git commit -m "Add leaving-students dues clearance panel for Accountant"`
5. `git add app/screens/my_services_screen.py` then `git commit -m "Add Vacate the room card to student My Services"`
6. `git add app/screens/main_window.py` then `git commit -m "Wire Checkouts screen, nav item and badge for Warden"`
7. `git add app/theme.py` then `git commit -m "Add Checkouts header icon"`
8. `git add tests/test_batch108.py` then `git commit -m "Add batch 108 checkout tests"`
9. `git add docs/ROLES.md` then `git commit -m "Document room checkout ownership in ROLES.md"`
