
## Batch 106: Renewal reminders and close at deadline
- renewal_service.remind_waiting (notice, once per student per day) and close_if_due (Administrator only).
- close_if_due runs when the Administrator opens/refreshes Room Renewals; there is no background timer, so a round closes the next time that screen loads after the deadline.
- Tests: 427 OK.
