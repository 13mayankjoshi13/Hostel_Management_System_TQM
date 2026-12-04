"""Accountant: fee charges and payments."""
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox

from app.services import finance_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class FeesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Fees", "Raise hostel charges, record payments and print receipt numbers.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Raise a charge", fonts)
        self.student_var, self.head_var = tk.StringVar(), tk.StringVar(value=finance_service.FEE_HEADS[0])
        self.amount_var = tk.StringVar()
        self.due_var = tk.StringVar(value=(date.today() + timedelta(days=15)).isoformat())
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Fee head", ttk.Combobox(card, textvariable=self.head_var, values=finance_service.FEE_HEADS, state="readonly"))
        form_row(card, fonts, 2, "Amount (Rs)", ttk.Entry(card, textvariable=self.amount_var))
        form_row(card, fonts, 3, "Due date", ttk.Entry(card, textvariable=self.due_var))
        row = tk.Frame(card, bg=card.cget("bg"))
        row.grid(row=4, column=1, sticky="w", pady=(10, 0))
        ttk.Button(row, text="Raise Charge", style="Primary.TButton", command=self.on_raise).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="For all hostellers", style="Secondary.TButton", command=self.on_bulk).pack(side="left")
        panel = build_panel(right, "Charges", fonts)
        self.tree = build_table(panel, ("id", "student", "head", "amount", "due", "status", "receipt"),
                                ("ID", "Student", "Head", "Amount", "Due", "Status", "Receipt"), (40, 130, 110, 90, 90, 70, 130), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("overdue", foreground=COLORS["danger"])
        pay = tk.Frame(panel, bg=COLORS["surface"])
        pay.pack(anchor="e", pady=(10, 0))
        self.method_var, self.ref_var = tk.StringVar(value="Cash"), tk.StringVar()
        ttk.Combobox(pay, textvariable=self.method_var, values=finance_service.METHODS, state="readonly", width=13).pack(side="left", padx=(0, 6))
        ttk.Entry(pay, textvariable=self.ref_var, width=18).pack(side="left", padx=(0, 6))
        ttk.Button(pay, text="Record Payment", style="Primary.TButton", command=self.on_pay).pack(side="left", padx=(0, 6))
        ttk.Button(pay, text="Waive", style="Secondary.TButton", command=self.on_waive).pack(side="left")
        tk.Label(panel, text="Reference: UPI / bank transaction id (not needed for cash).", bg=COLORS["surface"],
                 fg=COLORS["text_tertiary"], font=fonts["small"]).pack(anchor="e")

    def _run(self, fn, message=None):
        try:
            result = fn()
            self.refresh()
            if message:
                messagebox.showinfo("Fees", message(result))
        except ValidationError as e:
            messagebox.showerror("Fees", str(e))
        except Exception as e:
            handle_unexpected_error("Fees", "fees_ui", e)

    def _charge_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a charge first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_raise(self):
        self._run(lambda: finance_service.raise_charge(self._students.get(self.student_var.get()), self.head_var.get(),
                                                      self.amount_var.get(), self.due_var.get()))

    def on_bulk(self):
        if messagebox.askyesno("Fees", f"Raise {self.head_var.get()} of Rs {self.amount_var.get()} for every student with a room?"):
            self._run(lambda: finance_service.raise_for_hostellers(self.head_var.get(), self.amount_var.get(), self.due_var.get()),
                      lambda n: f"Raised for {n} students.")

    def on_pay(self):
        cid = self._charge_id()
        if cid is not None:
            self._run(lambda: finance_service.record_payment(cid, self.method_var.get(), self.ref_var.get()),
                      lambda r: f"Payment recorded. Receipt {r}.")

    def on_waive(self):
        cid = self._charge_id()
        if cid is not None and messagebox.askyesno("Waive", "Waive this charge? It will no longer be owed."):
            self._run(lambda: finance_service.waive_charge(cid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in finance_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in finance_service.list_charges():
            self.tree.insert("", "end", values=(c["charge_id"], c["student_name"], c["head"], c["amount"], c["due_date"],
                                                c["status"], c["receipt_number"] or "-"),
                             tags=("overdue" if c["overdue"] else "default",))
