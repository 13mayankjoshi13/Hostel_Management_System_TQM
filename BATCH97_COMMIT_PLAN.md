# Batch 97 commit plan
```
git add app/services/student_portal_service.py
git commit -m "Add read-only my_fees and my_certificates to the student portal service"

git add app/screens/my_fines_screen.py
git commit -m "Show the student's fee charges on My Fines with overdue highlighting"

git add app/screens/my_desk_screen.py
git commit -m "Show medical certificates issued to the student on My Desk"

git add tests/test_batch97.py
git commit -m "Add tests for student fee and certificate views and the screen ownership audit"

git add docs/ROLES.md
git commit -m "Document Batch 97 student visibility and ownership audit"

git push
```
