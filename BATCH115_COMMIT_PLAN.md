# Batch 115 commit plan: Counsellor role

1. `git add app/utils/session.py` then `git commit -m "Add Counsellor role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Counsellor as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Counsellor to the Staff login panel"`
4. `git add app/database/db.py` then `git commit -m "Add counselling_sessions table"`
5. `git add app/services/counselling_service.py` then `git commit -m "Add counselling service: requests, referrals, sessions, anonymous trends"`
6. `git add app/screens/counselling_screen.py` then `git commit -m "Add Counsellor Counselling and Wellbeing Trends screens"`
7. `git add app/screens/my_services_screen.py` then `git commit -m "Add counselling request card for students"`
8. `git add app/screens/welfare_screen.py` then `git commit -m "Add Refer to Counsellor button for Warden"`
9. `git add app/screens/main_window.py` then `git commit -m "Wire Counsellor screens, home page and badge"`
10. `git add app/screens/login_screen.py` then `git commit -m "Add Counsellor one-click login"`
11. `git add app/screens/user_screen.py` then `git commit -m "Add Counsellor to user management roles"`
12. `git add app/theme.py` then `git commit -m "Add Counsellor header icons"`
13. `git add app/database/seed_demo.py` then `git commit -m "Seed Counsellor demo account"`
14. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo counselling sessions"`
15. `git add tests/test_batch115.py` then `git commit -m "Add batch 115 Counsellor tests"`
16. `git add docs/ROLES.md` then `git commit -m "Document Counsellor role in ROLES.md"`
