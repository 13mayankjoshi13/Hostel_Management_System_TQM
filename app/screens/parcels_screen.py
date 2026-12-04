"""Staff front desk: parcels received for students."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import frontdesk_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class ParcelsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Parcels", "Log parcels and couriers that arrive for students, then hand them over.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Log a parcel", fonts)
        self.student_var, self.sender, self.desc = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Sender / courier", ttk.Entry(card, textvariable=self.sender))
        form_row(card, fonts, 2, "Description", ttk.Entry(card, textvariable=self.desc))
        ttk.Button(card, text="Log Parcel", style="Primary.TButton", command=self.on_log).grid(row=3, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Parcels", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.waiting = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Waiting for collection only", variable=self.waiting, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "sender", "desc", "received", "waiting"),
                                ("ID", "Student", "Sender", "Description", "Received", "Days waiting"), (40, 130, 110, 150, 120, 90), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("old", foreground=COLORS["danger"])
        ttk.Button(panel, text="Mark Handed Over", style="Secondary.TButton", command=self.on_collect).pack(anchor="e", pady=(10, 0))

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Parcels", str(e))
        except Exception as e:
            handle_unexpected_error("Parcels", "parcels_ui", e)

    def on_log(self):
        def go():
            frontdesk_service.log_parcel(self._students.get(self.student_var.get()), self.sender.get(), self.desc.get())
            self.sender.set("")
            self.desc.set("")
        self._run(go)

    def on_collect(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a parcel first.")
            return
        pid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: frontdesk_service.collect_parcel(pid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in frontdesk_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for p in frontdesk_service.list_parcels(self.waiting.get()):
            done = p["collected_at"] is not None
            wait = "Handed over" if done else p["days_waiting"]
            self.tree.insert("", "end", values=(p["parcel_id"], p["student_name"], p["sender"], p["description"], p["received_at"], wait),
                             tags=("old" if not done and p["days_waiting"] >= 3 else "default",))
