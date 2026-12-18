
## Batch 118: Alumni / Visiting Guest
- Role Alumni (session.GUEST_ROLES), login panel "Guest" (LOGIN_PANELS, _PANEL_TEXT), quick login alumni / alumni123. Account is not linked to a student; guest data is keyed by username.
- Tables guest_rooms (G1 to G3 seeded), guest_profiles, guest_stays. guest_service: Alumni my_profile/save_profile/request_stay/my_stays/cancel_stay (max 2 open stays); Warden list_stays/pending_count/free_rooms/approve/decline/check_in/check_out.
- Screens AlumniStays (home), AlumniProfile, Warden-only GuestStays with badge.
- Tests: 470 OK.
