
## Batch 112: Ownership fix, one-click demo logins, demo data
- Batch 111 shared EmergencySOS and ParentMessages between roles, failing 3 tests. Split into MySOS, EmergencySOS (Warden), GateSOS (Security), ParentMessages (Parent), WardenMessages (Warden). Screens no longer refresh in __init__ (all screens are built at login under whatever role).
- Login: _QUICK_LOGINS, one click signs in. seed_demo_extra.seed_extra() is idempotent and adds roommates if the database has fewer than 6 other residents.
- Tests: 442 OK.
