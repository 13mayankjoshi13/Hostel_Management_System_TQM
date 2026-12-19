# Roles and what each can do

| Feature | Super Admin | Admin | Warden | Staff | Student |
|---|---|---|---|---|---|
| Dashboard | yes | yes | yes | yes | own home |
| Students (add, edit, delete) | yes | yes | yes | view only | own details |
| Rooms (add, delete) | yes | yes | – | – | own room |
| Room allocation / release | yes | yes | yes | view only | – |
| Complaints (assign, resolve) | yes | yes | yes | yes | own |
| Leaves | yes | yes | yes | – | own |
| Fines (issue, cash, waive) | yes | yes | yes | – | own, pay online |
| Workers (add, deactivate) | yes | yes | – | – | – |
| Workers (attendance, job list) | yes | yes | – | yes | – |
| Calendar events (edit) | yes | yes | yes | read | read |
| Bug tracker, Quality | yes | yes | – | – | – |
| User accounts: Warden, Staff, Student | yes | yes | – | – | – |
| User accounts: Admin, Super Admin | yes | – | – | – | – |

Each role signs in on its own tab of the login screen (Student, Staff, Admin, Super Admin; Warden and Staff share the Staff tab) and sees only its own menu. The services enforce the same table, so a hidden screen cannot be reached by other means.
Default first-run account: `admin` is a **Super Admin** and must change its password at first login. An existing database promotes its oldest Administrator to Super Admin once.

## Batch 77 additions

| Feature | Super Admin / Admin | Warden | Staff | Student |
|---|---|---|---|---|
| Send notices (all, a hostel, one student) | yes | yes | yes | – |
| Delete notices | yes | – | – | – |
| Roll call (Present / Absent) | yes | yes | yes | own summary |
| Wardens (add, remove) | yes | – | – | sees own gender's warden |
| Emergency numbers (add, remove) | yes | – | – | read |

Students have a gender; rooms have a floor and an optional Boys/Girls hostel. A Boys room only takes male students and a Girls room only female students. Only the national numbers (112, 100, 101, 108, 1091) are pre-filled; add your university's own numbers in Wardens & Emergency.

## Batch 78 additions

- Student front page ("Home"): own attendance (30 days), fines due, latest notices for them, their gender's warden, upcoming events and emergency numbers. A student only ever sees their own data.
- Hostel Map: every role sees rooms by hostel and floor with bed counts; names of occupants are shown to staff roles only, students see counts and a star on their own room.
- Hostel Events: everyone reads upcoming events (filter by type); Wardens and admins add or delete them.
- Staff, Warden and admin dashboards add Present / Absent today and a Notices tab.

## Batch 79 additions

- **Settings** is in every role's footer link. Appearance (light/dark theme, accent colour) is saved per user; the last choice is used on the login screen of that computer. Colours too light for white button text are rejected.
- Audit log viewer, student data download and **Quality Monitoring** are inside Settings for Administrator and Super Admin only. Quality Monitoring is no longer in the main menu.
- Every student data download is written to the audit log.

## Batch 80 additions

Quality Monitoring (Settings, Administrator and Super Admin only) now has seven tabs: Defects (Pareto, fishbone), Six Sigma (DPMO, sigma level, p-chart), Variance, Taguchi (S/N and loss), FMEA (editable, RPN), SIPOC (editable) and Poka-Yoke (controls with the test that proves each).
Definitions are stated on each tab. Six Sigma and Variance count audit-log rows as operations and error-log rows as defects, and show "not enough data" below 5 days. Taguchi uses complaint resolution time; its tolerance (D0) and cost (A0) are your own settings. Nothing is estimated or pre-filled except the SIPOC rows, which describe how the application works.

## Batch 81 additions

Every list screen (Students, Rooms, Allocation, Complaints, Leaves, Fines, Workers, Bug Tracker, Users, Notices, Attendance, Events, Wardens & Emergency, and the student's My Complaints, My Leave, My Fines, My Notices) now shows a summary strip under its title with live counts, and every page title has an icon. The strip uses only the data the logged-in role is already allowed to see; if it cannot be computed it is hidden and the screen still works.

## Batch 83
- Attendance marking and the roster are Administrator / Super Admin only; Warden and Staff keep read-only totals on the dashboard.
- Dashboard quick actions and KPI cards are built per role and refreshed every 30 s.

## Batch 84
- Visitors (Staff, Warden, Administrator, Super Admin): check-in/out log; visits outside 9 AM-7 PM and overstays are flagged.
- Leave approval: a student's application is Pending; Warden, Administrator and Super Admin approve or reject (rejection needs a reason) and the student gets a notice. Leaves recorded by staff start as On Leave.
- Attendance monthly report and CSV export: Administrator and Super Admin only; below 75% is highlighted.
- Sidebar badges: unread notices for students, pending leaves for Warden and above.
- Global search (top bar): Staff sees complaints, Warden adds students, Administrator and Super Admin add rooms.

## Batch 87: specialist staff roles
Log in on the Staff tab. Each role opens on My Duty and sees only its own screens (plus Hostel Map, Events, Contacts, Calendar, Settings).
- Mess Staff: Food complaints (take, resolve), daily menu editor, meal feedback summary and comments.
- Maintenance Staff: Maintenance and Washroom complaints (take, resolve).
- Security Staff: Visitors, Gate Log (Out/In, entries after 10 PM flagged late), list of students currently out.
- Housekeeping Staff: Cleanliness complaints, daily floor cleaning checklist (Corridor, Washrooms, Common room, Stairs).
- Students rate meals on My Mess. Warden, Administrator and Super Admin see Gate Log, Mess and Cleaning; Administrator and Super Admin edit the menu and checklist.
- Specialists cannot see other complaint categories, attendance, fines, students or leaves. Staff, Warden and admins are unchanged.

## Batch 89: Super Admin and Administrator split
- Super Admin only: Security (unlock accounts, disable or enable, issue a temporary password that must be changed at next login, recent failed logins and lockouts), Backup (create, check, restore; a safety copy is made before every restore), Bug Tracker.
- Administrator and Super Admin: Reports (Occupancy, Fee dues, Complaint performance, each exportable to CSV).
- The last active Super Admin cannot be disabled; nobody can disable their own account.

## Batch 90: one owner per feature
| Role | Screens |
|---|---|
| Super Admin | Dashboard (accounts, security, backups), User Management, Security, Backup, Bug Tracker; Settings tabs Audit log and Quality Monitoring |
| Administrator | Dashboard (students, beds, rooms), Students, Rooms, Room Allocation, Reports, Wardens & Emergency (contacts); Settings tabs Hostel Timings and Data download |
| Warden | Dashboard (complaints, leaves, attendance), Hostel Map, Complaints, Leave Tracking, Attendance, Hostel Events, Calendar |
| Staff | Dashboard (workers, notices), Notices, Workers |
| Mess Staff | My Duty, Shift Log, Mess |
| Maintenance Staff | My Duty, Shift Log |
| Security Staff | My Duty, Shift Log, Gate Log, Visitors |
| Housekeeping Staff | My Duty, Shift Log, Cleaning |
| Student | Home and the My ... screens only |
Shared on purpose: Settings (own appearance and password), Dashboard / My Duty / Shift Log (home pages whose content is built per role). The top-bar search belongs to Administrator (it opens student profiles). The audit log is Super Admin only and student data download is Administrator only, also at service level.

## Batch 91: Warden tools (Warden only)
- Discipline: open a case (category, severity, what happened), close it with the action taken; repeat count per student.
- Inspections: record room checks (cleanliness 1-5, result, issues); lists occupied rooms not inspected in 14 days.
- Welfare: private notes with follow-up dates; overdue follow-ups show on the Welfare sidebar badge and the dashboard.
- Dashboard shows Open cases and Follow-ups due. Care services accept the Warden role only.

## Batch 92: Accountant (new role, Staff login tab)
- Owns Fines (moved from Administrator), Fees, Dues, Deposits. Test account: accountant / account123.
- Fees: raise a charge (Hostel rent, Mess fee, Electricity, Maintenance fund, Other) for one student or for every student with a room (never twice); record payment by Cash, UPI, Bank transfer or Card with a transaction reference; receipt number FEE-year-number; waive.
- Dues: unpaid fees and fines per student, oldest first, days overdue, follow-up log (what was done and when). Sidebar badge = overdue students.
- Deposits: receive one deposit per student; refund only after check-out and with nothing owed.
- Dashboard: collected today and this month, outstanding, overdue students, deposits held.
- Administrator keeps Reports (Occupancy, Complaint performance); Fee dues moved to the Accountant's Dues screen.

## Batch 93: Health tools (Warden only, no new role)
- Sick Room, Medicines and Certificates belong to the Warden. Student health is handled by the hostel warden in a college hostel, so no Medical Officer role was added.
- Sick Room: record a visit (complaint, diagnosis, treatment, outcome); residents resting stay listed until discharged; repeat visits in 30 days highlighted; issue medicine against a visit.
- Medicines: stock with reorder level and expiry; expired stock cannot be issued; restock with optional new expiry.
- Certificates: rest certificates up to 30 days, start no more than 7 days back.
- Warden dashboard: in sick room, low stock, expired/expiring, certificates this month; sidebar badges for residents resting and low stock.
- Health service accepts the Warden role only. Students do not yet see their certificates.

## Batch 94: Staff front desk (Staff role, no new role)
- Parcels: log a parcel for a student, mark it handed over; parcels waiting 3+ days shown in red. Sidebar badge = parcels waiting.
- Document Requests: Bonafide, NOC, hostel leaving certificate, ID card replacement, room allotment letter. Students raise them on My Desk, staff can add walk-ins; Pending to Ready to Issued, or Rejected with a reason; one open request per document per student.
- Expected Visitors: pre-approve a visitor up to 30 days ahead, cancel upcoming ones. Badge = visitors today. Security's Visitors screen is separate and unchanged.
- Student gets My Desk (read of own parcels, requests, approved visitors; can raise a request). Staff dashboard: parcels waiting, open requests, visitors today.
- Front-desk service accepts Staff only, except raise_request and my_desk for the student's own records.

## Batch 95: Specialist depth (no new roles)
- Maintenance Staff: Work Orders (priority Urgent to Low, Open to In Progress to Done, closing one can take a part out of stock) and Parts register.
- Security Staff: Patrol (log rounds per checkpoint, today's coverage, badge = checkpoints not covered) and Incidents (report, resolve with action taken, badge = open incidents).
- Housekeeping Staff: Supplies register (received, used, low-stock flag).
- Mess Staff: Kitchen Stock register with purchase cost and this month's spending.
- Each register accepts only its own role; stock cannot go below zero.

## Batch 96: Student services (no new roles)
- Student: My Services (request a room change, report a lost item and see items found at the desk, follow laundry bundles).
- Administrator: Room Changes. Approving picks a vacant room and moves the student (old bed released, new one allocated; old bed restored if the new room is refused). Reject needs a reason. Badge = pending.
- Security Staff: Lost and Found (log found items, hand back to a student, close). Badge = open entries.
- Housekeeping Staff: Laundry (receive a bundle of 1-30 items, then Washing, Ready, Collected). Badge = bundles ready.
- One pending room change per student. Outing requests stay with the existing Leaves; roommate feedback not built.

## Batch 97: Student visibility and ownership audit
- My Fines now lists the student's fee charges (read only; overdue in red, receipt number once paid) above the online-payable fines.
- My Desk now lists medical certificates issued to the student (read only).
- tests/test_batch97.py checks every menu item has one owner, every role screen has a menu entry, and only Settings, Dashboard, Duty and ShiftLog are shared.

## Batch 98: Outing pass with guardian permission (no new roles)
- Student (My Outings): request an outing (destination, purpose, leave 06:00-20:30, back the same day by 21:30, within 7 days). Needs a guardian on file and a hostel room; one open outing at a time. Print the pass once approved; cancel while pending or approved.
- Warden (Outings): keeps the guardian record per student (name, relation, mobile; students cannot edit it), calls the guardian, records how permission was taken and who gave it, then the pass is issued (OUT-year-id plus a 6-digit code). Deny needs a reason. Badge = pending requests.
- Security (Pass Check): enter pass number and code, let the student out (only on the pass date, once) and in. Writes to the gate log; returning more than 15 minutes after the return time is recorded as late and shows to the Warden. Badge = students out on a pass.

## Batch 99: Night roll call and Parent portal
- Night roll call (Warden, Attendance): the roll call has a "Tonight" column. Students out on an outing pass show "Out on pass ..., back by HH:MM", or "OVERDUE on pass ..." after the return time; students the gate log shows as out without a pass show "Gate log says out, no pass". "Night Roll: Mark All In-Hostel Present" marks everyone still unmarked and not away as Present and leaves away students for the Warden to decide. Today only. Attendance badge = students still unmarked.
- Parent (new role, own login tab): accounts are created by the Super Admin and linked to one student (up to two parent accounts per student). Read only, only the linked child: My Child (room, tonight's roll call, 30-day attendance, leave and gate status, current outing, fees and fines due, guardian on file), Fee Statement (fee charges, fines, deposit), Activity (leaves, outings, roll call, gate, complaints, sick room, medical certificates, discipline), Notices and Events (notices, upcoming events, parcels waiting). Parents cannot request, apply or change anything. Private welfare notes are not shown. Demo account: parent / parent123.

## Batch 100: Complaint to work order (Maintenance Staff)
- Work Orders shows the student complaints in the Maintenance categories (Maintenance, Washroom) that have no work order yet. "Make Work Order" picks the complaint up (assigned to the staff member), creates the order with the student's room as location and the chosen priority.
- Marking that order Done resolves the complaint automatically with the note "Fixed under work order #N" (and the part used). If the complaint was already resolved on Duty, the order still closes.
- The Duty screen is unchanged and still works for resolving complaints directly.

## Batch 101: Fee reminders (Accountant)
- Dues: "Send Reminder to Selected" and "Remind All Overdue". A reminder is a notice to that student (shown in My Notices and to their parent in Notices and Events) stating the amount due, and is logged as a follow-up. One reminder per student per day. "Last reminder" column added.
- Students and parents see fee charges due within 7 days in amber, overdue in red.
- Reminders are in-app notices only; SMS or email would need an external service.

## Batch 102: Semester room renewal
- Administrator: Room Renewals screen opens a round (term, deadline), shows keep/release/not replied, and closes the round. Closing releases rooms of students who chose Release; students who did not reply keep their rooms.
- Student: Room renewal card on My Room (Keep or Release until the deadline).
- Parent: read-only Room renewal row on My Child.

## Batch 103: Expected visitors at the gate
- Security Staff: Visitors screen lists today's pre-approved visitors (approved by Staff front desk) and checks them in with one click; the approval is marked used.

## Batch 104: Meal skip and plates to cook
- Student: Skip a meal card on My Mess (today up to 7 days ahead, undo allowed).
- Mess Staff: Plates to cook table on the Mess screen (hostellers minus approved leave minus skippers, per meal, next 3 days).

## Batch 105: Maintenance closes complaints through work orders
- Maintenance Staff can no longer resolve a complaint directly (service block and no Resolve button on Duty). Completing the linked work order resolves it. Warden and other roles are unchanged.

## Batch 106: Renewal reminders and close at deadline
- Administrator: "Remind Students Who Have Not Replied" sends a notice once per student per day; opening Room Renewals after the deadline closes the round automatically (releases only students who chose Release).

## Batch 107: Meal skip cutoff and visitor no-shows
- Student: same-day skips close at 06:00 Breakfast, 10:00 Lunch, 14:00 Snacks, 17:00 Dinner.
- Staff: Expected Visitors shows the last 7 days with Arrived, No-show or Cancelled.

## Batch 108: Room checkout and clearance
- Student: Vacate the room card on My Services (date and reason, cancel while open).
- Accountant: "Students leaving the hostel" panel on Dues; marks dues cleared only when nothing is unpaid.
- Warden: Checkouts screen; completes (releases the room after checking keys and room) or declines. Needs the Accountant's clearance first. Deposit refund stays with the Accountant on Deposits and now works after checkout.
- Parent: read-only Room checkout row on My Child (Batch 109).

## Batch 111: Emergency SOS, Parent-Warden Messages and QR Gate
- Student: raise an emergency SOS and view their own SOS history only.
- Warden and Security Staff: view active SOS alerts and acknowledge, respond or resolve them; Administrator and Super Admin have the same oversight capability.
- Parent: start/read/send messages only for the student linked to the parent login.
- Warden, Administrator and Super Admin: view parent conversation threads and reply. Messages are private to the linked student's conversation.
- Security Staff: scan the QR token on an approved outing pass using a keyboard-wedge QR scanner in Pass Check; manual pass number/code verification remains available.

## Batch 112: Exclusive SOS and message screens, one-click demo logins
- Student: My SOS (own alerts). Warden: SOS Queue and Parent Messages. Security Staff: SOS Alerts. Parent: Messages to Warden. Each screen now has one owner.
- Login: 11 one-click demo buttons (Student, Parent, Warden, Staff, Security, Mess, Maintenance, Housekeeping, Accountant, Admin, Super Admin). All use the seeded demo student and parent.
- seed_demo_extra seeds bugs, parent-Warden messages, outings with passes, SOS, roommate concern, renewal round, checkouts, meal skips and feedback, a work order linked to a complaint, deposit, medicine issue, cleaning checks and a room-change request.

## Batch 113: Digital student ID card
- Student: ID card (QR, registration, room, block, status) on the home dashboard, plus a Lost and Found card listing items waiting at the security desk.
- Warden, Administrator and Super Admin: top-bar search opens the student profile with the ID card; Reissue QR makes a new code and cancels the old one.
- Security Staff: ID Verify screen checks a scanned QR or a registration number and shows VALID or NOT VALID with the card.
- Lost and found demo data expanded (found, lost, returned and closed items).

## Batch 114: Dean / Chief Warden (new stakeholder)
- New role Dean with its own Leadership login panel and one-click demo account (dean / dean123).
- Dean: Hostel Overview (read-only hostel-wide figures and complaint handling per staff member) and Escalations (approve, reject or return matters with a note). No other role sees these screens.
- Warden: Escalate to Dean button on the Discipline screen; only the Warden can raise a matter.

## Batch 115: Counsellor (new stakeholder)
- New role Counsellor (Staff login tab, one-click demo counsellor / counsel123).
- Counsellor: Counselling (request queue, schedule, complete with a private note, decline) and Wellbeing Trends (anonymous totals by topic, no names). No other role can read session notes.
- Student: "Talk to the counsellor" card on My Services (request, cancel). Warden: Refer to Counsellor button on Welfare.

## Batch 116: Mess Committee Member (new stakeholder)
- New role Mess Committee (student representative; Student login tab, one-click demo mess_committee / committee123).
- Mess Committee: Menu Polls (create, live results, close), Meal Comments (written meal feedback without names) and Meetings (schedule, minutes, cancel). No other role sees these screens.
- Student: vote cards for open polls at the top of My Mess; one vote per poll, changeable until it closes.

## Batch 117: Auditor / Internal Compliance (new stakeholder)
- New role Auditor (Leadership login tab, one-click demo auditor / audit123).
- Auditor: Compliance Checks (read-only exception checks on fees, fines, deposits, stock and records, with "Raise Finding From Selected") and Audit Findings (register: raise, close with a note). The Auditor changes no financial, stock or student data.
- The audit-log viewer stays with Super Admin.

## Batch 118: Alumni / Visiting Guest (new external stakeholder)
- New role Alumni with its own Guest login tab and one-click demo account (alumni / alumni123).
- Alumni: Alumni Profile (name, batch year, organisation, phone) and My Stays (request a guest room for 1 to 7 nights, up to 4 guests; cancel while Requested or Approved). Alumni see no resident data.
- Warden: Guest Stays (approve with a free guest room, decline with a reason, check in on the arrival date, check out). Rooms G1 to G3 are seeded; overlapping bookings are refused.

## Batch 119: Inspector (Fire, Health, University) (new external stakeholder)
- New role Inspector in the External login tab (renamed from Guest login text), one-click demo inspector / inspect123.
- Inspector: Inspection Visits (record a Fire, Health or University checklist; 0 fails = Pass, 1 to 2 = Conditional, 3 or more = Fail; every failed item needs a remark) and Follow-ups (verify or reopen what the Warden marked done).
- Warden: Corrective Actions (each failed item becomes an action due in 14 days; the Warden marks it done with a note). Only the Warden sees this screen.
- This completes the six new stakeholder roles of batches 114 to 119.

## Rename: Dean is now Head Warden
- The Batch 114 role "Dean" is called "Head Warden" everywhere users see it. Existing accounts with the old role are moved to Head Warden when the database opens.
- Demo login is now head_warden / headwarden123 (an older database keeps its existing dean account and password, now with the Head Warden role).

## Batch 120: separate login panel for every stakeholder
- Head Warden, Counsellor, Mess Committee, Auditor, Alumni and Inspector each have their own tab on the login screen, grouped under Internal and External. The old Leadership and Guest tabs are gone, and Counsellor and Mess Committee no longer sit under Staff and Student.
- Selecting a stakeholder tab shows a "One-click demo login" button that signs in with the seeded account and opens that role's home screen. Logging in on the wrong tab is refused.

## Batch 121: demo accounts inside each login panel
- The shared "Demo accounts" grid under the login form is gone. Each tab now shows only its own one-click demo login: a single button for Student, Parent, Admin, Super Admin and each stakeholder, and one button per role (Warden, Staff, Security, Mess, Maintenance, Housekeeping, Accountant) on the Staff tab.
