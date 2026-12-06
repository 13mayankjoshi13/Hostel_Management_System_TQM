# Batch 99 commit plan
```
git add app/services/attendance_service.py
git commit -m "Add night roll call notes, summary and mark-all-present to attendance service"

git add app/screens/attendance_screen.py
git commit -m "Show Tonight column and night roll call button on Attendance"

git add app/utils/session.py
git commit -m "Add Parent to the role list"

git add app/utils/validation.py
git commit -m "Accept the Parent role in role validation"

git add app/services/auth_service.py
git commit -m "Allow Parent accounts linked to a student, with a Parent login panel"

git add app/services/profile_service.py
git commit -m "Look up the student's own account by role so parent accounts do not clash"

git add app/services/parent_service.py
git commit -m "Add read-only parent service for the linked student"

git add app/screens/parent_home_screen.py
git commit -m "Add Parent My Child summary screen"

git add app/screens/parent_fees_screen.py
git commit -m "Add Parent Fee Statement screen"

git add app/screens/parent_activity_screen.py
git commit -m "Add Parent Activity screen"

git add app/screens/parent_notices_screen.py
git commit -m "Add Parent Notices and Events screen"

git add app/screens/user_screen.py
git commit -m "Let Super Admin create Parent accounts linked to a student"

git add app/screens/login_screen.py
git commit -m "Add Parent login tab and demo account hint"

git add app/screens/main_window.py
git commit -m "Wire Parent screens, home screen and attendance badge into the main window"

git add app/theme.py
git commit -m "Add header icons for the Parent screens"

git add app/database/seed_demo.py
git commit -m "Seed the demo parent account"

git add tests/test_batch99.py
git commit -m "Add tests for night roll call and the Parent portal"

git add docs/ROLES.md
git commit -m "Document Batch 99 night roll call and Parent portal"

git push
```
