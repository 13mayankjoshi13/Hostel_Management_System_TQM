
## Batch 114: Dean / Chief Warden
- Role Dean (session.DEAN_ROLES, validate_role, user_screen list), login panel "Leadership" (LOGIN_PANELS, _PANEL_TEXT), quick login dean / dean123, seeded in seed_demo.
- escalations table; dean_service: Warden escalate; Dean overview, staff_review, list_escalations, open_count, decide. Every Dean function is Dean-only (Super Admin excluded).
- Screens DeanHome (home page, key "DeanHome") and DeanEscalations; badge on Escalations; Warden button on Discipline.
- Next roles reuse the Leadership/panel pattern: add role to session, validation, user_screen, LOGIN_PANELS, _PANEL_TEXT, _QUICK_LOGINS, seed_demo, ROLE_SCREENS, _home_screen.
- Tests: 454 OK.
