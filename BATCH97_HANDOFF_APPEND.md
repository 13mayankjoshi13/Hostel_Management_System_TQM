## Batch 97: Student visibility and audit
- student_portal_service.my_fees() and my_certificates() (own records only); My Fines shows fee charges; My Desk shows certificates.
- tests/test_batch97.py: ownership audit (one owner per screen, menu entries exist, shared screens fixed).
- Tests: 393 pass. Quality metrics: not measured.
- Known: some older services still accept several role groups at service level; menus, dashboards and Settings are exclusive.
