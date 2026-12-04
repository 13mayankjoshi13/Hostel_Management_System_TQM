"""Medical Officer: medicine stock with expiry and low-stock flags."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import health_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class MedicinesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Medicines", "Sick-room stock. Expired items cannot be issued.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Add a medicine", fonts)
        self.name, self.unit, self.qty, self.reorder, self.expiry = (tk.StringVar() for _ in range(5))
        self.unit.set("tablets")
        for i, (label, var) in enumerate((("Name", self.name), ("Unit", self.unit), ("Quantity", self.qty),
                                          ("Reorder at", self.reorder), ("Expiry (YYYY-MM-DD)", self.expiry))):
            form_row(card, fonts, i, label, ttk.Entry(card, textvariable=var))
        ttk.Button(card, text="Add Medicine", style="Primary.TButton", command=self.on_add).grid(row=5, column=1, sticky="w", pady=(10, 0))

        panel = build_panel(right, "Stock", fonts)
        self.tree = build_table(panel, ("id", "name", "qty", "reorder", "expiry", "note"),
                                ("ID", "Medicine", "In stock", "Reorder at", "Expiry", "Flag"), (40, 160, 90, 80, 90, 100), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("bad", foreground=COLORS["danger"])
        self.tree.tag_configure("warn", foreground=COLORS["warning"])
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.add_var, self.new_expiry = tk.StringVar(), tk.StringVar()
        ttk.Label(bar, text="Add").pack(side="left")
        ttk.Entry(bar, textvariable=self.add_var, width=6).pack(side="left", padx=4)
        ttk.Label(bar, text="New expiry").pack(side="left")
        ttk.Entry(bar, textvariable=self.new_expiry, width=11).pack(side="left", padx=4)
        ttk.Button(bar, text="Restock Selected", style="Secondary.TButton", command=self.on_restock).pack(side="left", padx=6)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Medicines", str(e))
        except Exception as e:
            handle_unexpected_error("Medicines", "medicines_ui", e)

    def on_add(self):
        def go():
            health_service.add_medicine(self.name.get(), self.unit.get(), self.qty.get(), self.reorder.get(), self.expiry.get())
            for v in (self.name, self.qty, self.reorder, self.expiry):
                v.set("")
        self._run(go)

    def on_restock(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a medicine first.")
            return
        mid = self.tree.item(sel[0])["values"][0]
        def go():
            health_service.restock(mid, self.add_var.get(), self.new_expiry.get().strip() or None)
            self.add_var.set("")
            self.new_expiry.set("")
        self._run(go)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for m in health_service.list_medicines():
            tag = "bad" if m["expired"] else "warn" if m["expiring"] or m["low"] else "default"
            self.tree.insert("", "end", values=(m["medicine_id"], m["name"], f"{m['quantity']} {m['unit']}", m["reorder_level"],
                                                m["expiry_date"], m["note"] or "-"), tags=(tag,))
