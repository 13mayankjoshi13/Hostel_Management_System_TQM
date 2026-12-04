"""Housekeeping Staff: laundry bundles."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import laundry_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class LaundryScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Laundry", "Receive a bundle, then move it through washing, ready and collected.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Receive a bundle", fonts)
        self.student_var, self.items = tk.StringVar(), tk.StringVar(value="5")
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Items", ttk.Entry(card, textvariable=self.items))
        ttk.Button(card, text="Receive", style="Primary.TButton", command=self.on_receive).grid(row=2, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Bundles", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.active = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Not yet collected", variable=self.active, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "items", "status", "since"), ("ID", "Student", "Items", "Status", "Last update"), (40, 150, 60, 80, 130), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("ready", foreground=COLORS["success"])
        ttk.Button(panel, text="Move to Next Step", style="Primary.TButton", command=self.on_advance).pack(anchor="e", pady=(10, 0))

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Laundry", str(e))
        except Exception as e:
            handle_unexpected_error("Laundry", "laundry_ui", e)

    def on_receive(self):
        self._run(lambda: laundry_service.receive(self._students.get(self.student_var.get()), self.items.get()))

    def on_advance(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a bundle first.")
            return
        oid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: laundry_service.advance(oid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in laundry_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for o in laundry_service.list_orders(self.active.get()):
            self.tree.insert("", "end", values=(o["order_id"], o["student_name"], o["items"], o["status"], o["updated_at"]),
                             tags=("ready" if o["status"] == "Ready" else "default",))
