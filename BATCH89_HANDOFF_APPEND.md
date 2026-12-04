
## Batch 89: Super Admin and Administrator get their own features
- Plan for all roles: docs/ROLE_FEATURE_PLAN.md (batches 89-97).
- Super Admin only: Security screen (security_service: unlock, set_enabled, force_reset, recent_events, summary) and Backup screen (backup_service: create_backup, list_backups, verify, restore_backup with safety copy, table_counts). Backups live in a backups folder next to the database.
- Administrator and Super Admin: Reports screen (report_service: occupancy, fee_dues, complaint_performance, export_csv). Administrator no longer has Bug Tracker.
- auth_service: status 'Disabled' gives its own login message.
- Tests: 358 pass. Stale tests updated to the uploaded attendance rules (Warden may mark attendance for today; fixed 2026-11-01 dates replaced by today).
- Quality metrics not measured.
