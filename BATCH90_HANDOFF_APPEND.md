
## Batch 90: one owner per feature
- ROLE_SCREENS reassigned so every screen belongs to one role; SHARED_SCREENS = Settings, Dashboard, Duty, ShiftLog (home pages built per role). Ownership table in docs/ROLES.md.
- Dashboard rebuilt per role (TABS, TABLES, _kpis_for): Super Admin (accounts, security, backups), Administrator (students, beds, dues), Warden (complaints, leaves, attendance, calendar), Staff (workers, notices).
- Settings tabs per role: Administrator = Hostel Timings + Data download; Super Admin = Audit log + Quality Monitoring. audit_service.read_audit_log is Super Admin only; export_students_csv is Administrator only.
- Top-bar search only for roles that own Students. Student home cards for warden, events and emergency numbers are display-only. backup_service.list_backups no longer creates the backups folder.
- Services still allow some cross-role calls (e.g. ADMIN_ROLES includes Super Admin); exclusivity is enforced in menus, dashboards, Settings and the audit/data/security services.
- Tests: 358 pass (test_roles now asserts one owner per screen; page_stats, settings, fine/worker screen tests updated).
