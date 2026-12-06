# Batch 100 commit plan
```
git add app/database/db.py
git commit -m "Add complaint_id column to work orders"

git add app/services/workshop_service.py
git commit -m "Create work orders from complaints and resolve the complaint when the order is done"

git add app/screens/work_orders_screen.py
git commit -m "Show complaints waiting and the order source on Work Orders"

git add tests/test_batch100.py
git commit -m "Add tests for complaint to work order flow"

git add docs/ROLES.md
git commit -m "Document Batch 100 complaint to work order"

git push
```
