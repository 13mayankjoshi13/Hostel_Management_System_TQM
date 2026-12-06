# Batch 102 commit plan: Semester room renewal

1. git add app/database/db.py
git commit -m "Add renewal_rounds and renewal_responses tables"

2. git add app/services/renewal_service.py
git commit -m "Add renewal service for opening, answering and closing rounds"

3. git add app/screens/renewals_screen.py
git commit -m "Add Administrator Room Renewals screen"

4. git add app/screens/main_window.py
git commit -m "Wire Renewals screen, nav item and badge for Administrator"

5. git add app/theme.py
git commit -m "Add Room Renewals header icon"

6. git add app/screens/my_room_screen.py
git commit -m "Add room renewal card to student My Room"

7. git add app/services/parent_service.py
git commit -m "Expose renewal status in parent overview"

8. git add app/screens/parent_home_screen.py
git commit -m "Show room renewal row on parent My Child"

9. git add tests/test_batch102.py
git commit -m "Add batch 102 renewal tests"

10. git add docs/ROLES.md
git commit -m "Document room renewal ownership in ROLES.md"