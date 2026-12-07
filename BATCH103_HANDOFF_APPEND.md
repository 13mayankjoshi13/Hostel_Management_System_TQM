
## Batch 103: Expected visitors at the gate
- Staff pre-approves (frontdesk_service); Security Staff checks in via visitor_service.check_in_expected, which logs the visit and sets visitor_preapprovals.visitor_id.
- New functions are Security-only; the Visitors screen refresh is now Security-only.
- Tests: 420 OK.
