
## Batch 92: Accountant role
- New role "Accountant" (session.FINANCE_ROLES, validation, Staff login tab, user management list). Seed account accountant / account123.
- finance_service: raise_charge, raise_for_hostellers, record_payment (receipt FEE-year-id), waive_charge, list_charges, dues, log_followup, followups, receive_deposit, refund_deposit, list_deposits, recent_payments, summary. Tables fee_charges, dues_followups, deposits.
- fine_service now requires the Accountant (issue, list, cash, waive). Fines screen moved from Administrator to Accountant. report_service lost fee_dues (Reports: Occupancy, Complaint performance).
- Screens Fees, Dues, Deposits; Accountant dashboard; Administrator dashboard now shows rooms and occupancy by floor instead of dues.
- Tests: 368 pass (tests/test_batch92.py, tests/finance_helper.py as_accountant; fines, home, page_stats, roles, batch89 tests updated for the new owner).
- Not done: students do not yet see fee charges on My Fines (only fines).
- Next: Batch 93 Medical Officer.
