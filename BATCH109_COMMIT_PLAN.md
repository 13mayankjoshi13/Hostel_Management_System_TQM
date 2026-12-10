# Batch 109 commit plan: Parent sees room checkout

1. `git add app/services/checkout_service.py` then `git commit -m "Add parent_view to checkout service"`
2. `git add app/services/parent_service.py` then `git commit -m "Include checkout status in parent overview"`
3. `git add app/screens/parent_home_screen.py` then `git commit -m "Show room checkout row on parent My Child"`
4. `git add tests/test_batch108.py` then `git commit -m "Test parent checkout visibility"`
5. `git add docs/ROLES.md` then `git commit -m "Document parent checkout row in ROLES.md"`
