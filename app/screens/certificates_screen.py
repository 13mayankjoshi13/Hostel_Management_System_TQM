"""Medical Officer: medical certificates."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import health_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class CertificatesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Certificates", f"Rest certificates, up to {health_service.MAX_CERT_DAYS} days each.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Issue a certificate", fonts)
        self.student_var, self.start, self.end, self.reason = (tk.StringVar() for _ in range(4))
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "From (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.start))
        form_row(card, fonts, 2, "To (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.end))
        form_row(card, fonts, 3, "Reason", ttk.Entry(card, textvariable=self.reason))
        ttk.Button(card, text="Issue", style="Primary.TButton", command=self.on_issue).grid(row=4, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Issued certificates", fonts)
        self.tree = build_table(panel, ("id", "student", "from", "to", "reason", "issued"),
                                ("ID", "Student", "From", "To", "Reason", "Issued"), (40, 140, 90, 90, 180, 120), height=12)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)

    def on_issue(self):
        try:
            health_service.issue_certificate(self._students.get(self.student_var.get()), self.start.get(), self.end.get(), self.reason.get())
            for v in (self.start, self.end, self.reason):
                v.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Certificates", str(e))
        except Exception as e:
            handle_unexpected_error("Certificates", "certificates_ui", e)

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in health_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in health_service.list_certificates():
            self.tree.insert("", "end", values=(c["cert_id"], c["student_name"], c["from_date"], c["to_date"], c["reason"], c["issued_at"]),
                             tags=("default",))
