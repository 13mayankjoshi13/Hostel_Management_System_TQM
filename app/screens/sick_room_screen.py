"""Medical Officer: sick-room visits, discharge and medicine issue."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import health_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class SickRoomScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students, self._meds = {}, {}
        section_header(self, "Sick Room", "Record visits, keep track of who is resting and issue medicines.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Record a visit", fonts)
        self.student_var, self.outcome_var = tk.StringVar(), tk.StringVar(value=health_service.OUTCOMES[0])
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        self.complaint, self.diagnosis, self.treatment = (tk.StringVar() for _ in range(3))
        form_row(card, fonts, 1, "Complaint", ttk.Entry(card, textvariable=self.complaint))
        form_row(card, fonts, 2, "Diagnosis", ttk.Entry(card, textvariable=self.diagnosis))
        form_row(card, fonts, 3, "Treatment", ttk.Entry(card, textvariable=self.treatment))
        form_row(card, fonts, 4, "Outcome", ttk.Combobox(card, textvariable=self.outcome_var, values=health_service.OUTCOMES, state="readonly"))
        ttk.Button(card, text="Save Visit", style="Primary.TButton", command=self.on_visit).grid(row=5, column=1, sticky="w", pady=(10, 0))

        panel = build_panel(right, "Visits", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.resting_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Resting in sick room only", variable=self.resting_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "complaint", "diagnosis", "outcome", "when", "n30"),
                                ("ID", "Student", "Complaint", "Diagnosis", "Outcome", "Seen", "Visits (30d)"),
                                (40, 120, 120, 110, 130, 120, 80), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("rest", foreground=COLORS["danger"])
        self.tree.tag_configure("frequent", foreground=COLORS["warning"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.med_var, self.qty_var = tk.StringVar(), tk.StringVar(value="1")
        self.med_combo = ttk.Combobox(actions, textvariable=self.med_var, state="readonly", width=24)
        self.med_combo.pack(side="left")
        ttk.Entry(actions, textvariable=self.qty_var, width=5).pack(side="left", padx=6)
        ttk.Button(actions, text="Issue Medicine", style="Secondary.TButton", command=self.on_issue).pack(side="left")
        ttk.Button(actions, text="Discharge", style="Primary.TButton", command=self.on_discharge).pack(side="right")

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Sick Room", str(e))
        except Exception as e:
            handle_unexpected_error("Sick Room", "sick_room_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a visit first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_visit(self):
        def go():
            health_service.open_visit(self._students.get(self.student_var.get()), self.complaint.get(), self.diagnosis.get(),
                                      self.treatment.get(), self.outcome_var.get())
            for v in (self.complaint, self.diagnosis, self.treatment):
                v.set("")
        self._run(go)

    def on_discharge(self):
        vid = self._selected()
        if vid is not None:
            self._run(lambda: health_service.discharge(vid))

    def on_issue(self):
        vid = self._selected()
        if vid is not None:
            self._run(lambda: health_service.issue_medicine(vid, self._meds.get(self.med_var.get()), self.qty_var.get()))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in health_service.student_options()}
        self.combo["values"] = list(self._students)
        self._meds = {f"{m['name']} ({m['quantity']} {m['unit']})": m["medicine_id"]
                      for m in health_service.list_medicines() if not m["expired"]}
        self.med_combo["values"] = list(self._meds)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for v in health_service.list_visits(self.resting_only.get()):
            tag = "rest" if v["outcome"] == health_service.RESTING else "frequent" if v["visits_30d"] >= 3 else "default"
            self.tree.insert("", "end", values=(v["visit_id"], v["student_name"], v["complaint"], v["diagnosis"], v["outcome"],
                                                v["visited_at"], v["visits_30d"]), tags=(tag,))
