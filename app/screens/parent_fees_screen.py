"""Parent: fee charges, fines and the deposit of the linked student."""
import tkinter as tk

from app.services import parent_service
from app.theme import COLORS, build_panel, build_table, section_header, status_tag, style_treeview_status_tags


def _rs(paise) -> str:
    return f"Rs {paise / 100:,.0f}"


class ParentFeesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Fee Statement", "Fee charges, fines and deposit. Payments are made by the student or at the accounts desk.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        a = build_panel(wrap, "Fee charges", fonts)
        self.fees = build_table(a, ("head", "amount", "due", "status", "paid", "receipt"), ("Fee", "Amount", "Due", "Status", "Paid on", "Receipt"),
                                (150, 90, 100, 80, 130, 130), height=6)
        self.fees.pack(fill="both", expand=True)
        b = build_panel(wrap, "Fines", fonts)
        self.fines = build_table(b, ("reason", "amount", "status", "paid", "receipt"), ("Reason", "Amount", "Status", "Paid on", "Receipt"),
                                 (220, 90, 80, 130, 130), height=4)
        self.fines.pack(fill="both", expand=True)
        self.deposit = tk.Label(wrap, text="", bg=COLORS["background"], fg=COLORS["text_secondary"], font=fonts["label"])
        self.deposit.pack(anchor="w", pady=(8, 0))
        for t in (self.fees, self.fines):
            style_treeview_status_tags(t)
        self.fees.tag_configure("overdue", foreground=COLORS["danger"])
        self.fees.tag_configure("soon", foreground=COLORS["warning"])

    def refresh(self):
        data = parent_service.fees()
        for t in (self.fees, self.fines):
            for r in t.get_children():
                t.delete(r)
        for c in data["charges"]:
            self.fees.insert("", "end", values=(c["head"], _rs(c["amount_paise"]), c["due_date"], c["status"], c["paid_at"] or "—", c["receipt_number"] or "—"),
                             tags=("overdue" if c["overdue"] else "soon" if c["due_soon"] else status_tag(c["status"]),))
        for f in data["fines"]:
            self.fines.insert("", "end", values=(f["reason"], _rs(f["amount_paise"]), f["status"], f["paid_at"] or "—", f["receipt_number"] or "—"),
                              tags=(status_tag(f["status"]),))
        d = data["deposit"]
        self.deposit.configure(text=f"Security deposit: {_rs(d['amount_paise'])}, {d['status'].lower()}" if d else "Security deposit: none recorded")
