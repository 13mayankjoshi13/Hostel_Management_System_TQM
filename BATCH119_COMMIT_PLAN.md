# Batch 119 commit plan: Inspector role

1. `git add app/utils/session.py` then `git commit -m "Add Inspector role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Inspector as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Inspector to the external login panel"`
4. `git add app/database/db.py` then `git commit -m "Add inspection visit, item and corrective action tables"`
5. `git add app/services/inspector_service.py` then `git commit -m "Add inspector service: visits, follow-ups, corrective actions"`
6. `git add app/screens/inspector_screens.py` then `git commit -m "Add Inspection Visits, Follow-ups and Corrective Actions screens"`
7. `git add app/screens/main_window.py` then `git commit -m "Wire Inspector and Corrective Actions screens, home page and badges"`
8. `git add app/screens/login_screen.py` then `git commit -m "Add Inspector one-click login and rename external tab"`
9. `git add app/screens/user_screen.py` then `git commit -m "Add Inspector to user management roles"`
10. `git add app/theme.py` then `git commit -m "Add Inspector header icons"`
11. `git add app/database/seed_demo.py` then `git commit -m "Seed Inspector demo account"`
12. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo inspections and corrective actions"`
13. `git add tests/test_batch119.py` then `git commit -m "Add batch 119 Inspector tests"`
14. `git add docs/ROLES.md` then `git commit -m "Document Inspector role in ROLES.md"`
