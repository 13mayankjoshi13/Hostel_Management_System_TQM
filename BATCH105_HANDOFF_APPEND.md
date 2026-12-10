
## Batch 105: Maintenance closes complaints through work orders
- resolve_complaint(..., via_work_order=False): Maintenance Staff are refused unless workshop_service.complete passes True.
- Closes the Duty-screen gap noted earlier. Other multi-role services (Administrator/Super Admin supervising) are intentional and unchanged.
- tests/test_batch100.py updated: the "resolved elsewhere" case now resolves as Warden.
- Tests: 425 OK.
