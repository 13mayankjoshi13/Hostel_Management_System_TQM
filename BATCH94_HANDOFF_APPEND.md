## Batch 94: Staff front desk
- Staff owns Parcels, DeskRequests, Expected (visitor pre-approval); Student owns MyDesk (own parcels, requests, approved visitors, can raise a request). No new role.
- frontdesk_service (Staff only; raise_request/my_desk also for the student's own records). Tables parcels, desk_requests, visitor_preapprovals.
- Staff dashboard: parcels waiting, open requests, visitors today; sidebar badges.
- Tests: 379 pass. Quality metrics: not measured.
- Gap: Security's Visitors screen does not yet show pre-approvals (kept separate to avoid shared features).
