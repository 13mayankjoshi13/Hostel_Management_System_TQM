"""Accountant: security deposits."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from app.services import finance_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class DepositsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        self._rows = {}
        section_header(self, "Deposits", "Security deposits are refunded after check-out, once nothing is owed.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Receive a deposit", fonts)
        self.student_var, self.amount_var = tk.StringVar(), tk.StringVar(value="5000")
        self.date_var = tk.StringVar(value=date.today().isoformat())
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Amount (Rs)", ttk.Entry(card, textvariable=self.amount_var))
        form_row(card, fonts, 2, "Received on", ttk.Entry(card, textvariable=self.date_var))
        ttk.Button(card, text="Receive Deposit", style="Primary.TButton", command=self.on_receive).grid(row=3, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Deposits", fonts)
        self.tree = build_table(panel, ("student", "amount", "received", "status", "room"),
                                ("Student", "Amount", "Received", "Status", "Has room"), (160, 100, 100, 90, 80), height=11)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        ttk.Button(panel, text="Refund Deposit", style="Secondary.TButton", command=self.on_refund).pack(anchor="e", pady=(10, 0))

    def _run(self, fn, message=None):
        try:
            result = fn()
            self.refresh()
            if message:
                messagebox.showinfo("Deposits", message(result))
        except ValidationError as e:
            messagebox.showerror("Deposits", str(e))
        except Exception as e:
            handle_unexpected_error("Deposits", "deposits_ui", e)

    def on_receive(self):
        self._run(lambda: finance_service.receive_deposit(self._students.get(self.student_var.get()), self.amount_var.get(), self.date_var.get()))

    def on_refund(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a deposit first.")
            return
        row = self._rows[sel[0]]
        self._run(lambda: finance_service.refund_deposit(row["student_id"]),
                  lambda p: f"Refund of {finance_service.rupees(p)} recorded for {row['student_name']}.")

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in finance_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        self._rows = {}
        for row in self.tree.get_children():
            self.tree.delete(row)
        for d in finance_service.list_deposits():
            item = self.tree.insert("", "end", values=(d["student_name"], d["amount"], d["received_on"], d["status"],
                                                       "Yes" if d["has_room"] else "No"), tags=("default",))
            self._rows[item] = d
