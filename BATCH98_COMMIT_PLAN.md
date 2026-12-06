# Batch 98 commit plan
```
git add app/database/db.py
git commit -m "Add guardians and outings tables"

git add app/services/outing_service.py
git commit -m "Add outing service: guardian record, requests, permission, pass issue and gate checks"

git add app/screens/my_outings_screen.py
git commit -m "Add My Outings screen for students to request outings and print passes"

git add app/screens/outings_screen.py
git commit -m "Add Outings screen for the Warden to record guardian permission and issue passes"

git add app/screens/pass_check_screen.py
git commit -m "Add Pass Check screen for Security to verify passes at the gate"

git add app/screens/main_window.py
git commit -m "Wire outing screens, role ownership and badges into the main window"

git add app/theme.py
git commit -m "Add header icons for the outing screens"

git add app/database/seed_demo.py
git commit -m "Seed a demo guardian for the demo student"

git add tests/test_batch98.py
git commit -m "Add tests for outing requests, permission, pass issue, gate check and late returns"

git add docs/ROLES.md
git commit -m "Document Batch 98 outing pass feature"

git push
```
