# Batch 113 commit plan: Digital student ID card and lost and found demo data

1. `git add app/database/db.py` then `git commit -m "Add student_id_cards table"`
2. `git add app/utils/qr.py` then `git commit -m "Add QR matrix helper that draws on a canvas"`
3. `git add app/services/id_card_service.py` then `git commit -m "Add ID card service: card, verify, reissue"`
4. `git add app/screens/id_card_widget.py` then `git commit -m "Add reusable ID card widget"`
5. `git add app/screens/id_verify_screen.py` then `git commit -m "Add Security ID Verify screen"`
6. `git add app/screens/student_home_screen.py` then `git commit -m "Show ID card and lost and found on the student dashboard"`
7. `git add app/screens/student_profile_dialog.py` then `git commit -m "Show ID card and Reissue QR in the student profile"`
8. `git add app/screens/main_window.py` then `git commit -m "Wire ID Verify for Security and open search for Warden"`
9. `git add app/theme.py` then `git commit -m "Add ID Verify header icon"`
10. `git add app/database/seed_demo_extra.py` then `git commit -m "Seed lost and found demo items"`
11. `git add tests/test_batch113.py` then `git commit -m "Add batch 113 ID card tests"`
12. `git add docs/ROLES.md` then `git commit -m "Document digital ID card in ROLES.md"`
