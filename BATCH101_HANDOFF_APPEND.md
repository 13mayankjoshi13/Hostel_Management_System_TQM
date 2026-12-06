## Batch 101: Fee reminders
- finance_service.send_reminder / send_reminders_overdue (Accountant only, one per student per day, notice + follow-up). dues() has last_reminder. due_soon flag in student_portal_service.my_fees and parent_service.fees; amber rows.
- Tests: 413 pass. Quality metrics: not measured.
- Limit: reminders are in-app notices; no SMS/email.
