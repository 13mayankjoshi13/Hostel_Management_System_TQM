## Batch 100: Complaint to work order
- workshop_service.complaint_queue and create_from_complaint; complete() resolves the linked complaint. work_orders.complaint_id added by migration. Work Orders screen has a "Student complaints waiting" panel and a From column.
- Tests: 409 pass. Quality metrics: not measured.
- Limit: Duty still lets Maintenance staff resolve the same complaint directly (shared screen kept).
