# Batch 118 commit plan: Alumni / Visiting Guest role

1. `git add app/utils/session.py` then `git commit -m "Add Alumni role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Alumni as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Guest login panel for Alumni"`
4. `git add app/database/db.py` then `git commit -m "Add guest room, profile and stay tables"`
5. `git add app/services/guest_service.py` then `git commit -m "Add guest service: profile, stay requests, Warden approvals"`
6. `git add app/screens/guest_screens.py` then `git commit -m "Add Alumni Profile, My Stays and Guest Stays screens"`
7. `git add app/screens/main_window.py` then `git commit -m "Wire Alumni and Guest Stays screens, home page and badge"`
8. `git add app/screens/login_screen.py` then `git commit -m "Add Guest tab and Alumni one-click login"`
9. `git add app/screens/user_screen.py` then `git commit -m "Add Alumni to user management roles"`
10. `git add app/theme.py` then `git commit -m "Add Alumni header icons"`
11. `git add app/database/seed_demo.py` then `git commit -m "Seed Alumni demo account"`
12. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed guest rooms and demo stays"`
13. `git add tests/test_batch118.py` then `git commit -m "Add batch 118 Alumni tests"`
14. `git add docs/ROLES.md` then `git commit -m "Document Alumni role in ROLES.md"`
