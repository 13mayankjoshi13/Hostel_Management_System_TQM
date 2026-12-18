# Rename Dean to Head Warden: commit plan

1. `git add app/utils/session.py` then `git commit -m "Rename Dean role to Head Warden"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Head Warden as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Use Head Warden in the Leadership login panel"`
4. `git add app/database/db.py` then `git commit -m "Move existing Dean accounts to Head Warden"`
5. `git add app/services/dean_service.py` then `git commit -m "Use Head Warden in service guards and messages"`
6. `git add app/screens/dean_home_screen.py` then `git commit -m "Use Head Warden wording on the overview screen"`
7. `git add app/screens/dean_escalations_screen.py` then `git commit -m "Use Head Warden wording on the escalations screen"`
8. `git add app/screens/discipline_screen.py` then `git commit -m "Rename Escalate to Dean button to Head Warden"`
9. `git add app/screens/main_window.py` then `git commit -m "Use Head Warden role in screen wiring"`
10. `git add app/screens/login_screen.py` then `git commit -m "Rename Dean one-click login to Head Warden"`
11. `git add app/screens/user_screen.py` then `git commit -m "Rename Dean in user management roles"`
12. `git add app/database/seed_demo.py` then `git commit -m "Seed head_warden demo account"`
13. `git add app/database/seed_demo_extra.py` then `git commit -m "Update demo escalations for Head Warden"`
14. `git add tests/test_batch114.py` then `git commit -m "Update batch 114 tests for the Head Warden rename"`
15. `git add tests/test_batch115.py` then `git commit -m "Update batch 115 tests for the Head Warden rename"`
16. `git add tests/test_batch116.py` then `git commit -m "Update batch 116 tests for the Head Warden rename"`
17. `git add tests/test_batch117.py` then `git commit -m "Update batch 117 tests for the Head Warden rename"`
18. `git add tests/test_batch118.py` then `git commit -m "Update batch 118 tests for the Head Warden rename"`
19. `git add tests/test_batch119.py` then `git commit -m "Update batch 119 tests for the Head Warden rename"`
20. `git add docs/ROLES.md` then `git commit -m "Document the Head Warden rename"`
