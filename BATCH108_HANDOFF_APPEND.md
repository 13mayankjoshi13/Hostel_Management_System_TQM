
## Batch 108: Room checkout and clearance
- checkout_service: Student request/cancel/my_checkout; Accountant pending_dues/clear_dues; Warden list_requests/open_count/complete_checkout/decline_checkout. Administrator is deliberately excluded.
- Completion re-checks unpaid fees and fines, then releases the allocation; finance_service.refund_deposit already requires a released room, so the deposit is refunded after checkout.
- The roommate-feedback idea was dropped: roommate_concerns already existed.
- Tests: 433 OK.
