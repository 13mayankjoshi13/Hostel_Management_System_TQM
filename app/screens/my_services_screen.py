"""Student: ask for a room change, report lost items, follow your laundry."""
import tkinter as tk
from tkinter import ttk, messagebox

from datetime import date
from app.services import counselling_service, checkout_service, roomchange_service, lostfound_service, laundry_service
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
        co = build_panel(wrap, "Vacate the room (checkout)", fonts)
        self.co_text = tk.Label(co, text="", anchor="w", justify="left", bg=COLORS["surface"], fg=COLORS["text_secondary"], font=fonts["body"], wraplength=700)
        self.co_text.pack(fill="x")
        bar3 = tk.Frame(co, bg=COLORS["surface"])
        bar3.pack(fill="x", pady=(8, 0))
        self.vac, self.vac_reason = tk.StringVar(value=date.today().isoformat()), tk.StringVar()
        ttk.Entry(bar3, textvariable=self.vac, width=12).pack(side="left")
        ttk.Entry(bar3, textvariable=self.vac_reason, width=34).pack(side="left", padx=6)
        ttk.Button(bar3, text="Request Checkout", style="Primary.TButton", command=self.on_checkout).pack(side="left")
        ttk.Button(bar3, text="Cancel Request", style="Secondary.TButton", command=self.on_cancel_checkout).pack(side="left", padx=6)
        cs = build_panel(wrap, "Talk to the counsellor (private)", fonts)
        bar4 = tk.Frame(cs, bg=COLORS["surface"])
        bar4.pack(fill="x")
        self.cs_topic, self.cs_msg = tk.StringVar(value=counselling_service.TOPICS[0]), tk.StringVar()
        ttk.Combobox(bar4, textvariable=self.cs_topic, values=counselling_service.TOPICS, state="readonly", width=18).pack(side="left")
        ttk.Entry(bar4, textvariable=self.cs_msg, width=34).pack(side="left", padx=6)
        ttk.Button(bar4, text="Request Session", style="Primary.TButton", command=self.on_counsel).pack(side="left")
        ttk.Button(bar4, text="Cancel Selected", style="Secondary.TButton", command=self.on_counsel_cancel).pack(side="left", padx=6)
        self.counsel = build_table(cs, ("id", "topic", "status", "when"), ("ID", "Topic", "Status", "Scheduled for"), (50, 150, 100, 150), height=3)
        self.counsel.pack(fill="both", expand=True, pady=(8, 0))
        for t in (self.rc, self.lost, self.laundry, self.counsel):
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

    def on_checkout(self):
        def go():
            checkout_service.request_checkout(self.vac.get(), self.vac_reason.get())
            self.vac_reason.set("")
        self._run(go, "Checkout")

    def on_cancel_checkout(self):
        self._run(checkout_service.cancel_checkout, "Checkout")

    def on_counsel(self):
        def go():
            counselling_service.request_session(self.cs_topic.get(), self.cs_msg.get())
            self.cs_msg.set("")
        self._run(go, "Counselling")

    def on_counsel_cancel(self):
        sel = self.counsel.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return
        sid = self.counsel.item(sel[0])["values"][0]
        self._run(lambda: counselling_service.cancel_request(sid), "Counselling")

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
                (self.laundry, [(o["order_id"], o["items"], o["status"], o["updated_at"]) for o in laundry_service.my_orders()]),
                (self.counsel, [(s["session_id"], s["topic"], s["status"], s["scheduled_at"] or "-") for s in counselling_service.my_requests()]))
        c = checkout_service.my_checkout()
        if c is None or c["status"] in ("Cancelled",):
            text = "Date (YYYY-MM-DD), reason, then Request Checkout. Dues must be clear and the Warden checks your room and keys."
        elif c["status"] == "Requested":
            dues = "cleared" if c["dues_cleared_at"] else (f"waiting (you owe {c['owed'] / 100:.2f})" if c["owed"] else "waiting for the Accountant")
            text = f"Checkout for {c['vacate_on']} requested. Dues: {dues}. Room and keys: waiting for the Warden."
        elif c["status"] == "Completed":
            text = f"Checkout completed. Your room was released. Warden note: {c['room_note']}"
        else:
            text = f"Checkout declined: {c['room_note']}"
        self.co_text.configure(text=text)
        for tree, rows in sets:
            for item in tree.get_children():
                tree.delete(item)
            for row in rows:
                tree.insert("", "end", values=row, tags=("default",))
