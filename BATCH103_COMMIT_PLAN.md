# Batch 103 commit plan: Expected visitors at the gate

1. `git add app/database/db.py` then `git commit -m "Add visitor_id column to visitor_preapprovals"`
2. `git add app/services/visitor_service.py` then `git commit -m "Add expected_today and check_in_expected for Security"`
3. `git add app/screens/visitor_screen.py` then `git commit -m "Add Expected today panel to Security Visitors screen"`
4. `git add tests/test_batch103.py` then `git commit -m "Add batch 103 expected visitor tests"`
5. `git add docs/ROLES.md` then `git commit -m "Document expected visitor check-in in ROLES.md"`
