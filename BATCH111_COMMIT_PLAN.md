# Batch 111 commit plan: Emergency SOS, parent-Warden messaging and QR gate verification

1. `git add app/database/db.py` then `git commit -m "Add emergency SOS and parent message tables and outing QR token migration"`
2. `git add app/services/safety_service.py` then `git commit -m "Add role-protected emergency SOS response workflow"`
3. `git add app/screens/emergency_sos_screen.py` then `git commit -m "Add student SOS and staff emergency response screen"`
4. `git add app/services/parent_message_service.py` then `git commit -m "Add private parent-Warden messaging service"`
5. `git add app/screens/parent_messages_screen.py` then `git commit -m "Add parent-Warden conversation screen"`
6. `git add app/services/outing_service.py` then `git commit -m "Issue QR tokens for approved outings and verify gate scans"`
7. `git add app/screens/pass_check_screen.py requirements.txt` then `git commit -m "Add QR scanner token support to gate pass verification"`
8. `git add app/screens/main_window.py` then `git commit -m "Wire SOS and parent messaging screens into role navigation"`
9. `git add tests/test_batch111.py` then `git commit -m "Add batch 111 emergency communication and QR validation tests"`
10. `git add docs/ROLES.md` then `git commit -m "Document SOS, parent messaging and QR gate permissions"`
11. `git add AI_CONTEXT_HANDOFF.md BATCH111_HANDOFF_APPEND.md BATCH111_COMMIT_PLAN.md` then `git commit -m "Document batch 111 implementation and handoff context"`
