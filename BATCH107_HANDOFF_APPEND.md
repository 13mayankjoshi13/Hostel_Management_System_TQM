
## Batch 107: Meal skip cutoff and visitor no-shows
- mess_service.MEAL_CUTOFF_HOUR (Breakfast 6, Lunch 10, Snacks 14, Dinner 17): same-day skips refused at or after the hour; future days unaffected; undo not restricted.
- frontdesk_service.recent_outcomes(days=7), Staff only. Visitor_id on the approval separates Arrived from No-show.
- test_batch104 now skips for tomorrow so it does not depend on the clock.
- Tests: 429 OK.
