# Batch 111 handoff append — Emergency SOS, Parent-Warden Messages, QR Gate

## Implemented
- Emergency SOS: Students can raise one active alert at a time with type, optional details and current room snapshot. Warden, Security Staff, Administrator and Super Admin can acknowledge, mark responding, and resolve. Actions are audit logged.
- Parent-Warden messaging: Parent accounts are scoped to their linked student. Parents can start a thread; Warden/Admin roles can view conversations and reply. Messages are limited to 1,000 characters and audit logged.
- QR outing gate verification: Approval issues a cryptographically random QR token in addition to the existing pass number/code. Printable passes render a QR image when the optional `qrcode[pil]` dependency is installed. Security can scan with a keyboard-wedge QR scanner (token enters the QR token field) and use Let Out / Let In. Existing pass-number + code remains as manual fallback.

## Files
- `app/database/db.py`: `emergency_sos`, `parent_messages`, and `outings.qr_token` migration.
- `app/services/safety_service.py`, `app/screens/emergency_sos_screen.py`
- `app/services/parent_message_service.py`, `app/screens/parent_messages_screen.py`
- `app/services/outing_service.py`, `app/screens/pass_check_screen.py`
- `app/screens/main_window.py`, `requirements.txt`, `tests/test_batch111.py`, `docs/ROLES.md`

## Permissions
- Student: raise and view own SOS.
- Warden/Security Staff (plus Administrator/Super Admin): view and update SOS queue.
- Parent: read/send messages only for the student linked to their login.
- Warden/Administrator/Super Admin: read/reply to parent conversations.
- Security Staff: QR scan verification through the existing Pass Check screen.

## Operational notes
- QR scanning uses a USB/Bluetooth keyboard-wedge scanner; no webcam scanning implementation is included.
- QR PNG generation is optional. If `qrcode[pil]` is not installed, the printable pass displays the opaque token as a fallback; install project requirements to enable the image.
- Emergency SOS is an in-app alert, not an SMS/cellular emergency dispatch. The student UI explicitly advises contacting hostel security directly for immediate help.
- Run `python -m unittest discover -s tests` after installing requirements.
