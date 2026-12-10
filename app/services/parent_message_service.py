"""Private parent-Warden messaging scoped to the parent's linked student."""
from app.database.db import get_connection
from app.utils import session
from app.utils.validation import ValidationError
from app.utils.logging_service import log_audit

def _student_id():
    role=session.get_role()
    if role not in ("Parent","Warden","Administrator","Super Admin"): raise ValidationError("This page is not available to your role.")
    if role=="Parent":
        sid=session.get_student_id()
        if not sid: raise ValidationError("Your parent account is not linked to a student.")
        return sid
    return None

def _rows(sql,p=()):
    c=get_connection()
    try:return [dict(r) for r in c.execute(sql,p)]
    finally:c.close()

def conversations():
    sid=_student_id()
    if sid is not None:
        return _rows("SELECT s.student_id,s.name,MAX(m.created_at) last_message FROM students s JOIN parent_messages m ON m.student_id=s.student_id WHERE s.student_id=? GROUP BY s.student_id",(sid,))
    session.require_roles(("Warden","Administrator","Super Admin"),"view parent conversations")
    return _rows("SELECT s.student_id,s.name,MAX(m.created_at) last_message FROM students s JOIN parent_messages m ON m.student_id=s.student_id GROUP BY s.student_id ORDER BY last_message DESC")

def messages(student_id=None):
    own=_student_id()
    if own is not None: sid=own
    else:
        session.require_roles(("Warden","Administrator","Super Admin"),"read parent messages")
        if not student_id: raise ValidationError("Select a student conversation.")
        sid=int(student_id)
    return _rows("SELECT message_id,sender_role,sender_name,body,created_at FROM parent_messages WHERE student_id=? ORDER BY message_id",(sid,))

def send_message(body,student_id=None):
    own=_student_id(); role=session.get_role()
    if own is not None: sid=own
    else:
        session.require_roles(("Warden","Administrator","Super Admin"),"reply to parents")
        if not student_id: raise ValidationError("Select a student conversation.")
        sid=int(student_id)
    body=" ".join(str(body or "").split())
    if len(body)<2: raise ValidationError("Write a message before sending.")
    if len(body)>1000: raise ValidationError("Messages must be 1000 characters or fewer.")
    if not _rows("SELECT 1 FROM students WHERE student_id=?",(sid,)): raise ValidationError("Student not found.")
    c=get_connection()
    try:c.execute("INSERT INTO parent_messages(student_id,sender_role,sender_name,body) VALUES(?,?,?,?)",(sid,role,session.get_user(),body));c.commit()
    finally:c.close()
    log_audit("Parent Messages","Send",str(sid),"Success",f"{role} sent a parent-Warden message.")
    return sid
