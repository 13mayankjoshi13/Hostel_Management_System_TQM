## Batch 96: Student services
- Student: MyServices. Administrator: RoomChanges (approve moves the student, restores old bed on failure). Security: LostFound. Housekeeping: Laundry. No new roles.
- Services roomchange_service, lostfound_service, laundry_service (role-guarded, student side limited to own records). Tables room_change_requests, lost_found, laundry_orders.
- Tests: 389 pass. Quality metrics: not measured.
- Not built: roommate feedback; outing requests stay with Leaves.
