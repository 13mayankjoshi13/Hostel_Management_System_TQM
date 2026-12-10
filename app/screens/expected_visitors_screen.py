"""Staff front desk: visitors approved in advance."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from app.services import frontdesk_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class ExpectedVisitorsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Expected Visitors", "Approve a visit in advance, up to 30 days ahead.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Pre-approve a visitor", fonts)
        self.student_var, self.name, self.rel = tk.StringVar(), tk.StringVar(), tk.StringVar(value=frontdesk_service.RELATIONS[0])
        self.day, self.purpose = tk.StringVar(value=date.today().isoformat()), tk.StringVar()
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Visitor name", ttk.Entry(card, textvariable=self.name))
        form_row(card, fonts, 2, "Relation", ttk.Combobox(card, textvariable=self.rel, values=frontdesk_service.RELATIONS, state="readonly"))
        form_row(card, fonts, 3, "Visit date (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.day))
        form_row(card, fonts, 4, "Purpose", ttk.Entry(card, textvariable=self.purpose))
        ttk.Button(card, text="Approve", style="Primary.TButton", command=self.on_add).grid(row=5, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Upcoming visits", fonts)
        self.tree = build_table(panel, ("id", "date", "visitor", "relation", "student", "purpose"),
                                ("ID", "Date", "Visitor", "Relation", "Student", "Purpose"), (40, 90, 120, 80, 120, 140), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("today", foreground=COLORS["accent"])
        ttk.Button(panel, text="Cancel Selected", style="Secondary.TButton", command=self.on_cancel).pack(anchor="e", pady=(10, 0))
        past = build_panel(right, "Last 7 days", fonts)
        self.past = build_table(past, ("date", "visitor", "student", "outcome"), ("Date", "Visitor", "Student", "Outcome"), (90, 130, 130, 90), height=5)
        self.past.pack(fill="both", expand=True)
        style_treeview_status_tags(self.past)
        self.past.tag_configure("noshow", foreground=COLORS["warning"])

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Expected Visitors", str(e))
        except Exception as e:
            handle_unexpected_error("Expected Visitors", "expected_visitors_ui", e)

    def on_add(self):
        def go():
            frontdesk_service.pre_approve(self._students.get(self.student_var.get()), self.name.get(), self.rel.get(), self.day.get(), self.purpose.get())
            self.name.set("")
            self.purpose.set("")
        self._run(go)

    def on_cancel(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an approval first.")
            return
        aid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: frontdesk_service.cancel_preapproval(aid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in frontdesk_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)
        keep_selection(self.past, self._rebuild_past)

    def _rebuild_past(self):
        for row in self.past.get_children():
            self.past.delete(row)
        for a in frontdesk_service.recent_outcomes():
            self.past.insert("", "end", values=(a["visit_date"], a["visitor_name"], a["student_name"], a["outcome"]),
                             tags=("noshow" if a["outcome"] == "No-show" else "default",))

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        today = date.today().isoformat()
        for a in frontdesk_service.list_preapprovals():
            self.tree.insert("", "end", values=(a["approval_id"], a["visit_date"], a["visitor_name"], a["relation"], a["student_name"], a["purpose"]),
                             tags=("today" if a["visit_date"] == today else "default",))
