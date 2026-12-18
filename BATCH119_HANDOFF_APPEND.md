
## Batch 119: Inspector (Fire, Health, University)
- Role Inspector (session.INSPECTOR_ROLES) in the "Guest" login panel (text now "External login"), quick login inspector / inspect123.
- Tables inspection_visits, inspection_items, corrective_actions. inspector_service: CHECKLISTS (6 items each), Inspector record_visit/list_visits/followups/verify/reopen/awaiting_verification_count; Warden list_actions/mark_done/warden_open_count.
- Screens InspectionVisits (home), InspectorFollowups, Warden-only CorrectiveActions.
- seed_demo_extra imports inspector_service for the checklists.
- All six requested stakeholder roles (Dean, Counsellor, Mess Committee, Auditor, Alumni, Inspector) are done. Not chosen earlier: Vendor / Supplier, Local Guardian.
- Tests: 474 OK.

## Rename: Dean is now Head Warden
- Role string "Dean" became "Head Warden" (session.DEAN_ROLES keeps its constant name; dean_service and the Dean* screen keys are unchanged internally). db.py updates users.role on startup. Quick login head_warden / headwarden123.
