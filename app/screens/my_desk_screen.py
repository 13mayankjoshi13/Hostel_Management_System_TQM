"""Student: parcels waiting at the desk, document requests and approved visitors."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import frontdesk_service, student_portal_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, section_header, style_treeview_status_tags


class MyDeskScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "My Desk", "Parcels waiting for you, certificates you asked for and visitors approved for you.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        parcels = build_panel(wrap, "Parcels", fonts)
        self.parcels = build_table(parcels, ("sender", "desc", "received", "state"), ("Sender", "Description", "Received", "Status"),
                                   (130, 220, 130, 110), height=3)
        self.parcels.pack(fill="both", expand=True)
        reqs = build_panel(wrap, "Document requests", fonts)
        self.reqs = build_table(reqs, ("kind", "purpose", "status", "note"), ("Document", "Purpose", "Status", "Note"), (190, 180, 80, 160), height=4)
        self.reqs.pack(fill="both", expand=True)
        for t in (self.parcels, self.reqs):
            style_treeview_status_tags(t)
        bar = tk.Frame(reqs, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(8, 0))
        self.kind, self.purpose = tk.StringVar(value=frontdesk_service.KINDS[0]), tk.StringVar()
        ttk.Combobox(bar, textvariable=self.kind, values=frontdesk_service.KINDS, state="readonly", width=28).pack(side="left")
        ttk.Entry(bar, textvariable=self.purpose, width=24).pack(side="left", padx=6)
        ttk.Button(bar, text="Request", style="Primary.TButton", command=self.on_request).pack(side="left")
        certs = build_panel(wrap, "Medical certificates issued to you", fonts)
        self.certs = build_table(certs, ("from", "to", "reason", "issued"), ("From", "To", "Reason", "Issued"), (100, 100, 220, 140), height=2)
        self.certs.pack(fill="both", expand=True)
        style_treeview_status_tags(self.certs)
        visitors = build_panel(wrap, "Visitors approved for you", fonts)
        self.visitors = build_table(visitors, ("date", "name", "relation", "purpose"), ("Date", "Visitor", "Relation", "Purpose"), (100, 150, 100, 200), height=3)
        self.visitors.pack(fill="both", expand=True)
        style_treeview_status_tags(self.visitors)

    def on_request(self):
        try:
            frontdesk_service.raise_request(self.kind.get(), self.purpose.get())
            self.purpose.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("My Desk", str(e))
        except Exception as e:
            handle_unexpected_error("My Desk", "my_desk_ui", e)

    def refresh(self):
        data = frontdesk_service.my_desk()
        for tree, rows in ((self.parcels, [(p["sender"], p["description"], p["received_at"], "Collected" if p["collected_at"] else "Waiting at desk")
                                           for p in data["parcels"]]),
                           (self.reqs, [(r["kind"], r["purpose"], r["status"], r["note"] or "-") for r in data["requests"]]),
                           (self.certs, [(c["from_date"], c["to_date"], c["reason"], c["issued_at"]) for c in student_portal_service.my_certificates()]),
                           (self.visitors, [(v["visit_date"], v["visitor_name"], v["relation"], v["purpose"]) for v in data["visitors"]])):
            for item in tree.get_children():
                tree.delete(item)
            for row in rows:
                tree.insert("", "end", values=row, tags=("default",))
