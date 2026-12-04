"""Student: ask for a room change, report lost items, follow your laundry."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import roomchange_service, lostfound_service, laundry_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, section_header, style_treeview_status_tags


class MyServicesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "My Services", "Room change, lost and found and laundry in one place.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))

        rc = build_panel(wrap, "Room change", fonts)
        self.rc = build_table(rc, ("id", "from", "to", "reason", "status", "note"), ("ID", "From", "To", "Reason", "Status", "Decision note"), (40, 60, 60, 220, 80, 160), height=3)
        self.rc.pack(fill="both", expand=True)
        bar = tk.Frame(rc, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(8, 0))
        self.reason = tk.StringVar()
        ttk.Entry(bar, textvariable=self.reason, width=44).pack(side="left")
        ttk.Button(bar, text="Request Change", style="Primary.TButton", command=self.on_request).pack(side="left", padx=6)
        ttk.Button(bar, text="Withdraw Selected", style="Secondary.TButton", command=self.on_withdraw).pack(side="left")

        lf = build_panel(wrap, "Lost and found", fonts)
        self.lost = build_table(lf, ("kind", "desc", "place", "status"), ("", "Item", "Place", "Status"), (90, 240, 140, 80), height=4)
        self.lost.pack(fill="both", expand=True)
        bar2 = tk.Frame(lf, bg=COLORS["surface"])
        bar2.pack(fill="x", pady=(8, 0))
        self.what, self.where = tk.StringVar(), tk.StringVar()
        ttk.Entry(bar2, textvariable=self.what, width=30).pack(side="left")
        ttk.Entry(bar2, textvariable=self.where, width=16).pack(side="left", padx=6)
        ttk.Button(bar2, text="Report Lost Item", style="Primary.TButton", command=self.on_lost).pack(side="left")

        ld = build_panel(wrap, "Laundry", fonts)
        self.laundry = build_table(ld, ("id", "items", "status", "when"), ("ID", "Items", "Status", "Last update"), (50, 60, 100, 150), height=3)
        self.laundry.pack(fill="both", expand=True)
        for t in (self.rc, self.lost, self.laundry):
            style_treeview_status_tags(t)

    def _run(self, fn, title):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror(title, str(e))
        except Exception as e:
            handle_unexpected_error(title, "my_services_ui", e)

    def on_request(self):
        def go():
            roomchange_service.request_change(self.reason.get())
            self.reason.set("")
        self._run(go, "Room change")

    def on_withdraw(self):
        sel = self.rc.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return
        rid = self.rc.item(sel[0])["values"][0]
        self._run(lambda: roomchange_service.withdraw(rid), "Room change")

    def on_lost(self):
        def go():
            lostfound_service.report_lost(self.what.get(), self.where.get())
            self.what.set("")
            self.where.set("")
        self._run(go, "Lost and found")

    def refresh(self):
        lf = lostfound_service.my_view()
        sets = ((self.rc, [(q["request_id"], q["from_room"], q["to_room"] or "-", q["reason"], q["status"], q["note"] or "-") for q in roomchange_service.my_requests()]),
                (self.lost, [("Found, at desk", f["description"], f["location"], "Open") for f in lf["found"]]
                            + [("I lost", i["description"], i["location"], i["status"]) for i in lf["lost"]]),
                (self.laundry, [(o["order_id"], o["items"], o["status"], o["updated_at"]) for o in laundry_service.my_orders()]))
        for tree, rows in sets:
            for item in tree.get_children():
                tree.delete(item)
            for row in rows:
                tree.insert("", "end", values=row, tags=("default",))
