# Role feature plan (Batches 89 onward)

Batch 90 enforced the rule below: each screen belongs to exactly one role (see ROLE_SCREENS and SHARED_SCREENS in main_window.py).

Rule: every role owns screens no other role has. Shared screens (Hostel Map, Events, Calendar, Contacts, Settings) are read-only for most roles.

| Role | Owns (unique) | Batch |
|---|---|---|
| Super Admin | Security centre (unlock, disable, temporary passwords, failed logins), Backup and restore, Bug Tracker, Users | 89 |
| Administrator | Reports centre (occupancy, fee dues, complaint performance, CSV), Rooms, Workers | 89 |
| Warden | Discipline cases, room inspections, student welfare notes, night roll-call, leave decisions, sick room, medicines, certificates | 91, 93 |
| Accountant (new) | Fee structure, payments and receipts, dues follow-up, security deposit refunds | 92 |
| Staff (front desk) | Parcels, document and NOC requests, visitor pre-approval, notices | 94 |
| Maintenance, Security, Housekeeping, Mess Staff | Work orders with priority and parts, patrol rounds and incident reports, supplies, stock and expenses | 97 |
| Student | Room change request, lost and found, laundry, roommate feedback, outing requests | 98 |

No further new roles: college hostel work fits the existing roles. Medical work sits with the Warden; Super Admin keeps quality and audit views.
