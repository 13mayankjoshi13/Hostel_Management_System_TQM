## Batch 99: Night roll call and Parent portal
- Attendance roster has note/away per student (outing pass, gate log); night_summary and mark_all_present (Warden roles, today only).
- New role Parent: LOGIN_PANELS["Parent"], validate_role, user_screen, create_user (linked to a student, max 2 per student; Student uniqueness check now per role), parent_service (read only, session student only), four Parent-owned screens, demo parent / parent123.
- Tests: 406 pass. Quality metrics: not measured.
- Limit: parents cannot see welfare notes; no parent self-signup (Super Admin creates accounts).
