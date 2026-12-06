# Batch 101 commit plan
```
git add app/services/finance_service.py
git commit -m "Add fee reminders and last reminder date to the finance service"

git add app/screens/dues_screen.py
git commit -m "Add Send Reminder and Remind All Overdue to Dues with a Last reminder column"

git add app/services/student_portal_service.py
git commit -m "Flag fee charges due within 7 days in the student fee list"

git add app/screens/my_fines_screen.py
git commit -m "Show due-soon fee charges in amber on My Fines"

git add app/services/parent_service.py
git commit -m "Flag fee charges due within 7 days in the parent fee statement"

git add app/screens/parent_fees_screen.py
git commit -m "Show due-soon fee charges in amber on the Parent Fee Statement"

git add tests/test_batch101.py
git commit -m "Add tests for fee reminders and due-soon flags"

git add docs/ROLES.md
git commit -m "Document Batch 101 fee reminders"

git push
```
