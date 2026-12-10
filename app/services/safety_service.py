"""Student emergency SOS workflow with role-checked acknowledgement and closure."""
from app.database.db import get_connection
from app.utils import session
from app.utils.logging_service import log_audit
from app.utils.validation import ValidationError, validate_record_id

TYPES = ("Medical", "Security", "Fire", "Personal safety", "Other")

def _rows(sql, params=()):
    c=get_connection()
    try: return [dict(r) for r in c.execute(sql,params)]
    finally: c.close()

def raise_sos(kind, details=""):
    session.require_roles(("Student",), "raise an emergency SOS")
    sid=session.get_student_id()
    if not sid: raise ValidationError("Your account is not linked to a student record.")
    if kind not in TYPES: raise ValidationError("Choose a valid emergency type.")
    details=" ".join(str(details or "").split())[:300]
    active=_rows("SELECT 1 FROM emergency_sos WHERE student_id=? AND status IN ('Open','Acknowledged','Responding')",(sid,))
    if active: raise ValidationError("You already have an active SOS. Contact the Warden directly if this is a new emergency.")
    c=get_connection()
    try:
        room=c.execute("SELECT r.room_number FROM allocations a JOIN rooms r ON r.room_id=a.room_id WHERE a.student_id=? AND a.status='Active'",(sid,)).fetchone()
        cur=c.execute("INSERT INTO emergency_sos(student_id,room_number,kind,details) VALUES(?,?,?,?)",(sid,room[0] if room else "Not allocated",kind,details))
        c.commit(); ident=cur.lastrowid
    finally: c.close()
    log_audit("Emergency SOS","Raise",str(ident),"Success",f"Student raised {kind} SOS.")
    return ident

def list_sos(active_only=True):
    session.require_roles(("Warden","Security Staff","Administrator","Super Admin"),"view emergency SOS alerts")
    where="WHERE e.status != 'Resolved'" if active_only else ""
    return _rows(f"""SELECT e.*,s.name AS student_name,s.registration_number FROM emergency_sos e
        JOIN students s ON s.student_id=e.student_id {where} ORDER BY CASE e.status WHEN 'Open' THEN 0 WHEN 'Acknowledged' THEN 1 ELSE 2 END,e.created_at DESC""")

def update_sos(sos_id,status,note=""):
    session.require_roles(("Warden","Security Staff","Administrator","Super Admin"),"update emergency SOS alerts")
    ident=validate_record_id(sos_id,"Select an SOS alert.")
    if status not in ("Acknowledged","Responding","Resolved"): raise ValidationError("Invalid SOS status.")
    note=" ".join(str(note or "").split())[:300]
    c=get_connection()
    try:
        cur=c.execute("UPDATE emergency_sos SET status=?, response_note=?, handled_by=?, updated_at=datetime('now') WHERE sos_id=? AND status IN ('Open','Acknowledged','Responding')",(status,note,session.get_user(),ident)); c.commit()
        if cur.rowcount!=1: raise ValidationError("This SOS is already resolved or no longer exists.")
    finally: c.close()
    log_audit("Emergency SOS",status,str(ident),"Success","SOS response status updated.")

def my_sos():
    session.require_roles(("Student",),"view your SOS alerts")
    sid=session.get_student_id()
    return _rows("SELECT * FROM emergency_sos WHERE student_id=? ORDER BY sos_id DESC LIMIT 20",(sid,))
