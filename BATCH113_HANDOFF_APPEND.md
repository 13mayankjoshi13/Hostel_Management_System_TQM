
## Batch 113: Digital student ID card
- id_card_service: my_card (Student), card_for/reissue (Warden roles), verify (Security Staff only; QR token or registration number).
- QR drawn from the qrcode package matrix on a Tk canvas; without the package the card shows a "QR unavailable" note and still verifies by registration number.
- Warden gets the top-bar student search; search hits with a student_id open the profile.
- Tests: 449 OK.
