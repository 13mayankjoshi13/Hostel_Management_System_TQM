"""Run a call as the Accountant, then put the previous session back."""
from app.utils import session


def as_accountant(fn, *args, **kwargs):
    saved = (session._username, session._role, session._student_id)
    session.set_session("acc", "Accountant")
    try:
        return fn(*args, **kwargs)
    finally:
        session._username, session._role, session._student_id = saved
