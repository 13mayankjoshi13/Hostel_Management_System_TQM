"""Parent: one-page summary of the linked student."""
import tkinter as tk

from app.services import parent_service
from app.theme import COLORS, build_panel, build_table, section_header, style_treeview_status_tags


def _rs(paise) -> str:
    return f"Rs {paise / 100:,.0f}"


class ParentHomeScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "My Child", "A live summary. Everything here is read only.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Summary", fonts)
        self.tree = build_table(panel, ("what", "value"), ("", ""), (190, 460), height=14)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("warn", foreground=COLORS["danger"])

    def refresh(self):
        o = parent_service.overview()
        s, room, att, gate, g = o["student"], o["room"], o["attendance"], o["gate"], o["guardian"]
        pct = f"{att['percent']}%" if att["percent"] is not None else "no roll calls yet"
        rows = [("Student", f"{s['name']} ({s['registration_number']})", 0),
                ("Room", f"{room['room_number']}, {room['room_type']}, floor {room['floor']}" if room else "No room allotted", 0),
                ("Tonight's roll call", o["tonight"], o["tonight"] == "Absent"),
                ("Attendance, last 30 days", f"{pct} ({att['Present']} present, {att['Absent']} absent)", att["percent"] is not None and att["percent"] < 75),
                ("On leave today", "Yes" if o["on_leave"] else "No", 0),
                ("Last gate movement", f"{gate['direction']} at {gate['logged_at']}" + (" (late)" if gate["late"] else "") if gate else "None recorded", gate and gate["late"]),
                ("Current outing", f"{o['outing']['destination']}, {o['outing']['out_at']} to {o['outing']['return_by'][-5:]} ({o['outing']['status']})" if o["outing"] else "None", 0),
                ("Fees due", _rs(o["fees_due_paise"]), o["fees_due_paise"] > 0),
                ("Fines due", _rs(o["fines_due_paise"]), o["fines_due_paise"] > 0),
                ("Room checkout", (f"Vacating on {o['checkout']['vacate_on']}, dues {'cleared' if o['checkout']['dues_cleared_at'] else 'pending'}" if o["checkout"]["status"] == "Requested" else "Completed, room released") if o["checkout"] else "None requested", bool(o["checkout"]) and o["checkout"]["status"] == "Requested"),
                ("Room renewal", f"{o['renewal']['term']}: {o['renewal']['choice'] or 'not answered yet'} (deadline {o['renewal']['deadline']})" if o["renewal"] else "No round open", bool(o["renewal"]) and not o["renewal"]["choice"]),
                ("Guardian on file", f"{g['name']} ({g['relation']}), {g['phone']}" if g else "Not on file. Ask the Warden to add it.", not g),
                ("Hostel contact", f"Warden: {o['warden']}" if o["warden"] else "Warden", 0)]
        for r in self.tree.get_children():
            self.tree.delete(r)
        for what, value, warn in rows:
            self.tree.insert("", "end", values=(what, value), tags=("warn" if warn else "default",))
