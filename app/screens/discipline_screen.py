"""Warden: discipline cases."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import care_service, dean_service, student_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class DisciplineScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Discipline", "Record incidents and close them with the action taken.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Open a case", fonts)
        self.student_var, self.cat_var, self.sev_var = tk.StringVar(), tk.StringVar(value=care_service.CASE_CATEGORIES[0]), tk.StringVar(value="Minor")
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Category", ttk.Combobox(card, textvariable=self.cat_var, values=care_service.CASE_CATEGORIES, state="readonly"))
        form_row(card, fonts, 2, "Severity", ttk.Combobox(card, textvariable=self.sev_var, values=care_service.SEVERITIES, state="readonly"))
        self.desc = tk.Text(card, height=4, width=28, wrap="word", font=fonts["body"], relief="solid", bd=1)
        form_row(card, fonts, 3, "What happened", self.desc)
        ttk.Button(card, text="Open Case", style="Primary.TButton", command=self.on_open).grid(row=4, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Cases", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open cases only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "category", "severity", "status", "action", "when"),
                                ("ID", "Student", "Category", "Severity", "Status", "Action taken", "Opened"),
                                (40, 130, 120, 70, 70, 140, 130), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("serious", foreground=COLORS["danger"])
        close = tk.Frame(panel, bg=COLORS["surface"])
        close.pack(anchor="e", pady=(10, 0))
        self.action_var = tk.StringVar(value=care_service.CASE_ACTIONS[0])
        ttk.Combobox(close, textvariable=self.action_var, values=care_service.CASE_ACTIONS, state="readonly", width=26).pack(side="left", padx=(0, 8))
        ttk.Button(close, text="Close Case", style="Secondary.TButton", command=self.on_close).pack(side="left")
        ttk.Button(close, text="Escalate to Head Warden", style="Secondary.TButton", command=self.on_escalate).pack(side="left", padx=(8, 0))

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Discipline", str(e))
        except Exception as e:
            handle_unexpected_error("Discipline", "discipline_ui", e)

    def on_open(self):
        def go():
            care_service.open_case(self._students.get(self.student_var.get()), self.cat_var.get(), self.sev_var.get(),
                                   self.desc.get("1.0", "end"))
            self.desc.delete("1.0", "end")
        self._run(go)

    def on_close(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a case first.")
            return
        cid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: care_service.close_case(cid, self.action_var.get()))

    def on_escalate(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a case first.")
            return
        v = self.tree.item(sel[0])["values"]

        def go():
            dean_service.escalate("Discipline case", f"{v[2]} case: {v[1]}",
                                  f"{v[3]} {v[2]} case for {v[1]} (case {v[0]}), status {v[4]}.", v[0])
            messagebox.showinfo("Discipline", "Sent to the Head Warden.")
        self._run(go)

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in student_service.get_all_students()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in care_service.list_cases(self.open_only.get()):
            tag = "serious" if c["severity"] == "Serious" and c["status"] == "Open" else "default"
            self.tree.insert("", "end", values=(c["case_id"], c["student_name"], c["category"], c["severity"], c["status"],
                                                c["action_taken"] or "-", c["created_at"]), tags=(tag,))
