# Batch 116 commit plan: Mess Committee Member role

1. `git add app/utils/session.py` then `git commit -m "Add Mess Committee role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Mess Committee as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Mess Committee to the Student login panel"`
4. `git add app/database/db.py` then `git commit -m "Add menu poll and committee meeting tables"`
5. `git add app/services/committee_service.py` then `git commit -m "Add committee service: polls, meetings, anonymous meal comments"`
6. `git add app/screens/committee_screens.py` then `git commit -m "Add Menu Polls, Meetings and Meal Comments screens"`
7. `git add app/screens/my_mess_screen.py` then `git commit -m "Add poll vote cards to student My Mess"`
8. `git add app/screens/main_window.py` then `git commit -m "Wire Mess Committee screens, home page and badges"`
9. `git add app/screens/login_screen.py` then `git commit -m "Add Mess Committee one-click login"`
10. `git add app/screens/user_screen.py` then `git commit -m "Add Mess Committee to user management roles"`
11. `git add app/theme.py` then `git commit -m "Add Mess Committee header icons"`
12. `git add app/database/seed_demo.py` then `git commit -m "Seed Mess Committee demo account"`
13. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo polls, meetings and meal comments"`
14. `git add tests/test_batch116.py` then `git commit -m "Add batch 116 Mess Committee tests"`
15. `git add docs/ROLES.md` then `git commit -m "Document Mess Committee role in ROLES.md"`
