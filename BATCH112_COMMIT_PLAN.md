# Batch 112 commit plan: Fix screen ownership, one-click demo logins, demo data

1. `git add app/screens/emergency_sos_screen.py` then `git commit -m "Give SOS screen an explicit mode and stop refreshing on construction"`
2. `git add app/screens/parent_messages_screen.py` then `git commit -m "Give parent messages screen an explicit mode and stop refreshing on construction"`
3. `git add app/screens/main_window.py` then `git commit -m "Give SOS and parent message screens one owner role each"`
4. `git add app/screens/login_screen.py` then `git commit -m "Add one-click demo login buttons for every role"`
5. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo data for bugs, messages, outings, SOS, renewals, checkouts and more"`
6. `git add app/main.py` then `git commit -m "Run the extra demo seed at start-up"`
7. `git add tests/test_batch112.py` then `git commit -m "Add batch 112 demo login and seed tests"`
8. `git add docs/ROLES.md` then `git commit -m "Document batch 112 in ROLES.md"`
