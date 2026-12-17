# Batch 117 commit plan: Auditor role

1. `git add app/utils/session.py` then `git commit -m "Add Auditor role group"`
2. `git add app/utils/validation.py` then `git commit -m "Accept Auditor as a valid role"`
3. `git add app/services/auth_service.py` then `git commit -m "Add Auditor to the Leadership login panel"`
4. `git add app/database/db.py` then `git commit -m "Add audit_findings table"`
5. `git add app/services/audit_findings_service.py` then `git commit -m "Add auditor service: compliance checks and findings register"`
6. `git add app/screens/audit_screens.py` then `git commit -m "Add Compliance Checks and Audit Findings screens"`
7. `git add app/screens/main_window.py` then `git commit -m "Wire Auditor screens, home page and badge"`
8. `git add app/screens/login_screen.py` then `git commit -m "Add Auditor one-click login"`
9. `git add app/screens/user_screen.py` then `git commit -m "Add Auditor to user management roles"`
10. `git add app/theme.py` then `git commit -m "Add Auditor header icons"`
11. `git add app/database/seed_demo.py` then `git commit -m "Seed Auditor demo account"`
12. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed demo audit findings"`
13. `git add tests/test_batch117.py` then `git commit -m "Add batch 117 Auditor tests"`
14. `git add docs/ROLES.md` then `git commit -m "Document Auditor role in ROLES.md"`
