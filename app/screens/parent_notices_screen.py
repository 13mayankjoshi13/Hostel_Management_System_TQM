"""Parent: notices, upcoming events and parcels waiting for the linked student."""
import tkinter as tk
from tkinter import ttk

from app.services import parent_service
from app.theme import COLORS, build_panel, build_table, section_header, show_detail_dialog, style_treeview_status_tags


class ParentNoticesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._notices = []
        section_header(self, "Notices and Events", "What the hostel has told the students, and what is coming up.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        a = build_panel(wrap, "Notices (double-click to read)", fonts)
        self.notices = build_table(a, ("when", "title", "by"), ("Sent", "Title", "From"), (130, 360, 100), height=7)
        self.notices.pack(fill="both", expand=True)
        self.notices.bind("<Double-Button-1>", self._open)
        b = build_panel(wrap, "Upcoming events", fonts)
        self.events = build_table(b, ("date", "title", "kind"), ("Date", "Event", "Type"), (100, 320, 140), height=5)
        self.events.pack(fill="both", expand=True)
        c = build_panel(wrap, "Parcels waiting at the desk", fonts)
        self.parcels = build_table(c, ("sender", "desc", "when"), ("Sender", "Description", "Received"), (140, 260, 140), height=2)
        self.parcels.pack(fill="both", expand=True)
        for t in (self.notices, self.events, self.parcels):
            style_treeview_status_tags(t)

    def _open(self, event=None):
        sel = self.notices.selection()
        if sel:
            n = self._notices[self.notices.index(sel[0])]
            show_detail_dialog(title=n["title"], fields={"Sent": n["created_at"], "From": n["created_by"]}, full_text=n["body"])

    def refresh(self):
        data = parent_service.notices_and_events()
        self._notices = data["notices"]
        for t in (self.notices, self.events, self.parcels):
            for r in t.get_children():
                t.delete(r)
        for n in data["notices"]:
            self.notices.insert("", "end", values=(n["created_at"], n["title"], n["created_by"]), tags=("default",))
        for e in data["events"]:
            self.events.insert("", "end", values=(e["event_date"], e["title"], e["kind"]), tags=("default",))
        for p in data["parcels"]:
            self.parcels.insert("", "end", values=(p["sender"], p["description"], p["received_at"]), tags=("default",))
