"""Alumni: profile and stay requests. Warden: guest stay approvals."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import guest_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class _Base(tk.Frame):
    title = ""

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror(self.title, str(e))
        except Exception as e:
            handle_unexpected_error(self.title, "guest_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a stay first.")
            return None
        return self.tree.item(sel[0])["values"][0]


class AlumniProfileScreen(_Base):
    title = "Alumni Profile"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Alumni Profile", "Tell us who you are. You need a profile before you can request a stay.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        card = form_card(wrap, "Your details", fonts)
        self.vars = {k: tk.StringVar() for k in ("name", "year", "org", "phone")}
        for i, (key, label) in enumerate((("name", "Full name"), ("year", "Batch year"), ("org", "Organisation"), ("phone", "Phone"))):
            form_row(card, fonts, i, label, ttk.Entry(card, textvariable=self.vars[key]))
        ttk.Button(card, text="Save Profile", style="Primary.TButton", command=self.on_save).grid(row=4, column=1, sticky="w", pady=(10, 0))

    def on_save(self):
        v = self.vars
        self._run(lambda: guest_service.save_profile(v["name"].get(), v["year"].get(), v["org"].get(), v["phone"].get()))

    def refresh(self):
        p = guest_service.my_profile()
        if p:
            for key, col in (("name", "full_name"), ("year", "batch_year"), ("org", "organisation"), ("phone", "phone")):
                self.vars[key].set(p[col] or "")


class AlumniStaysScreen(_Base):
    title = "My Stays"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "My Stays", "Request a guest room for up to 7 nights. The Warden approves and assigns the room.", fonts)
        left, right = split_layout(self, 380)
        card = form_card(left, "Request a stay", fonts)
        self.day, self.nights, self.guests, self.purpose = tk.StringVar(), tk.StringVar(value="1"), tk.StringVar(value="1"), tk.StringVar()
        form_row(card, fonts, 0, "Arrival (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.day))
        form_row(card, fonts, 1, "Nights", ttk.Combobox(card, textvariable=self.nights, values=[str(i) for i in range(1, 8)], state="readonly"))
        form_row(card, fonts, 2, "Guests", ttk.Combobox(card, textvariable=self.guests, values=["1", "2", "3", "4"], state="readonly"))
        form_row(card, fonts, 3, "Purpose", ttk.Entry(card, textvariable=self.purpose))
        ttk.Button(card, text="Request Stay", style="Primary.TButton", command=self.on_request).grid(row=4, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "My requests", fonts)
        self.tree = build_table(panel, ("id", "arrive", "nights", "guests", "status", "room", "note"),
                                ("ID", "Arrival", "Nights", "Guests", "Status", "Room", "Note"), (40, 85, 55, 55, 80, 60, 150), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        ttk.Button(panel, text="Cancel Selected", style="Secondary.TButton", command=self.on_cancel).pack(anchor="e", pady=(10, 0))

    def on_request(self):
        def go():
            guest_service.request_stay(self.day.get(), self.nights.get(), self.guests.get(), self.purpose.get())
            self.day.set("")
            self.purpose.set("")
        self._run(go)

    def on_cancel(self):
        sid = self._selected()
        if sid is not None:
            self._run(lambda: guest_service.cancel_stay(sid))

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for s in guest_service.my_stays():
            self.tree.insert("", "end", values=(s["stay_id"], s["arrive_on"], s["nights"], s["guests"], s["status"], s["room"] or "-", s["note"] or ""))


class GuestStaysScreen(_Base):
    title = "Guest Stays"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Guest Stays", "Alumni and visiting guests who asked for a guest room.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Stay requests", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "guest", "batch", "arrive", "nights", "guests", "purpose", "status", "room"),
                                ("ID", "Guest", "Batch", "Arrival", "Nights", "Guests", "Purpose", "Status", "Room"),
                                (40, 120, 50, 85, 50, 50, 170, 80, 60), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.room, self.reason = tk.StringVar(), tk.StringVar()
        self.combo = ttk.Combobox(actions, textvariable=self.room, state="readonly", width=16)
        self.combo.pack(side="left")
        ttk.Button(actions, text="Show Free Rooms", style="Secondary.TButton", command=self.on_rooms).pack(side="left", padx=6)
        ttk.Button(actions, text="Approve", style="Primary.TButton", command=self.on_approve).pack(side="left")
        ttk.Entry(actions, textvariable=self.reason, width=22).pack(side="left", padx=(12, 6))
        ttk.Button(actions, text="Decline", style="Secondary.TButton", command=self.on_decline).pack(side="left")
        ttk.Button(actions, text="Check In", style="Secondary.TButton", command=lambda: self._one(guest_service.check_in)).pack(side="left", padx=(12, 6))
        ttk.Button(actions, text="Check Out", style="Secondary.TButton", command=lambda: self._one(guest_service.check_out)).pack(side="left")
        self._rooms = {}

    def _one(self, fn):
        sid = self._selected()
        if sid is not None:
            self._run(lambda: fn(sid))

    def on_rooms(self):
        sid = self._selected()
        if sid is None:
            return
        try:
            rooms = guest_service.free_rooms(sid)
        except ValidationError as e:
            messagebox.showerror(self.title, str(e))
            return
        self._rooms = {f"{r['label']} ({r['beds']} beds)": r["guest_room_id"] for r in rooms}
        self.combo["values"] = list(self._rooms)
        self.room.set(next(iter(self._rooms), ""))
        if not self._rooms:
            messagebox.showinfo(self.title, "No guest room is free for these dates.")

    def on_approve(self):
        sid = self._selected()
        if sid is not None:
            self._run(lambda: guest_service.approve(sid, self._rooms.get(self.room.get())))

    def on_decline(self):
        sid = self._selected()
        if sid is not None:
            def go():
                guest_service.decline(sid, self.reason.get())
                self.reason.set("")
            self._run(go)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for s in guest_service.list_stays(self.open_only.get()):
            self.tree.insert("", "end", values=(s["stay_id"], s["guest_name"], s["batch_year"] or "-", s["arrive_on"], s["nights"],
                                                s["guests"], s["purpose"], s["status"], s["room"] or "-"))
