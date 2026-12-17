# Batch 114 commit plan: Dean / Chief Warden role

1. `git add app/utils/session.py` then `git commit -m "Add Dean role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Dean as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Leadership login panel for Dean"`
4. `git add app/database/db.py` then `git commit -m "Add escalations table"`
5. `git add app/services/dean_service.py` then `git commit -m "Add Dean service: overview, staff review, escalations"`
6. `git add app/screens/dean_home_screen.py` then `git commit -m "Add Dean Hostel Overview screen"`
7. `git add app/screens/dean_escalations_screen.py` then `git commit -m "Add Dean Escalations screen"`
8. `git add app/screens/discipline_screen.py` then `git commit -m "Add Escalate to Dean button for Warden"`
9. `git add app/screens/main_window.py` then `git commit -m "Wire Dean screens, home page and badge"`
10. `git add app/screens/login_screen.py` then `git commit -m "Add Leadership tab and Dean one-click login"`
11. `git add app/screens/user_screen.py` then `git commit -m "Add Dean to user management roles"`
12. `git add app/theme.py` then `git commit -m "Add Dean header icons"`
13. `git add app/database/seed_demo.py` then `git commit -m "Seed Dean demo account"`
14. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo escalations"`
15. `git add tests/test_batch114.py` then `git commit -m "Add batch 114 Dean tests"`
16. `git add docs/ROLES.md` then `git commit -m "Document Dean role in ROLES.md"`
