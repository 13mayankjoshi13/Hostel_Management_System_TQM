"""Warden: guardian details and outing requests. Permission is taken from the guardian, then the pass is issued."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import outing_service, student_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags, status_tag)


class OutingsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Outings", "Call the guardian on file, record their permission and the pass is issued.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Guardian on file", fonts)
        self.student_var, self.g_name = tk.StringVar(), tk.StringVar()
        self.g_rel, self.g_phone = tk.StringVar(value=outing_service.RELATIONS[0]), tk.StringVar()
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Guardian name", ttk.Entry(card, textvariable=self.g_name))
        form_row(card, fonts, 2, "Relation", ttk.Combobox(card, textvariable=self.g_rel, values=outing_service.RELATIONS, state="readonly"))
        form_row(card, fonts, 3, "Mobile number", ttk.Entry(card, textvariable=self.g_phone))
        ttk.Button(card, text="Save Guardian", style="Primary.TButton", command=self.on_guardian).grid(row=4, column=1, sticky="w", pady=(10, 0))
        gp = build_panel(left, "Guardians", fonts)
        self.guardians = build_table(gp, ("student", "name", "relation", "phone"), ("Student", "Guardian", "Relation", "Mobile"), (110, 100, 70, 90), height=6)
        self.guardians.pack(fill="both", expand=True)
        style_treeview_status_tags(self.guardians)
        self.guardians.tag_configure("missing", foreground=COLORS["warning"])

        panel = build_panel(right, "Requests", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.pending = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Pending only", variable=self.pending, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "dest", "leave", "back", "guardian", "phone", "status"),
                                ("ID", "Student", "Destination", "Leave", "Return by", "Guardian", "Call", "Status"),
                                (40, 100, 90, 105, 105, 90, 90, 80), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("late", foreground=COLORS["danger"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.mode, self.spoke, self.note = tk.StringVar(value=outing_service.MODES[0]), tk.StringVar(), tk.StringVar()
        ttk.Combobox(actions, textvariable=self.mode, values=outing_service.MODES, state="readonly", width=24).pack(side="left")
        ttk.Entry(actions, textvariable=self.spoke, width=16).pack(side="left", padx=4)
        ttk.Label(actions, text="spoke to / reason").pack(side="left")
        ttk.Button(actions, text="Deny", style="Secondary.TButton", command=self.on_deny).pack(side="right", padx=3)
        ttk.Button(actions, text="Permission Given: Issue Pass", style="Primary.TButton", command=self.on_grant).pack(side="right", padx=3)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Outings", str(e))
        except Exception as e:
            handle_unexpected_error("Outings", "outings_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_guardian(self):
        def go():
            outing_service.set_guardian(self._students.get(self.student_var.get()), self.g_name.get(), self.g_rel.get(), self.g_phone.get())
            self.g_name.set("")
            self.g_phone.set("")
        self._run(go)

    def on_grant(self):
        oid = self._selected()
        if oid is not None:
            def go():
                number = outing_service.grant(oid, self.mode.get(), self.spoke.get())
                self.spoke.set("")
                messagebox.showinfo("Pass issued", f"Pass {number} issued. The student can now print it.")
            self._run(go)

    def on_deny(self):
        oid = self._selected()
        if oid is not None:
            def go():
                outing_service.deny(oid, self.spoke.get())
                self.spoke.set("")
            self._run(go)

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in student_service.get_all_students()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)
        for row in self.guardians.get_children():
            self.guardians.delete(row)
        for g in outing_service.list_guardians():
            self.guardians.insert("", "end", values=(g["student_name"], g["name"] or "Not on file", g["relation"] or "-", g["phone"] or "-"),
                                  tags=("default" if g["name"] else "missing",))

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for o in outing_service.list_requests(self.pending.get()):
            self.tree.insert("", "end", values=(o["outing_id"], o["student_name"], o["destination"], o["out_at"], o["return_by"],
                                                o["guardian_name"], o["guardian_phone"], o["status"] + (" (late)" if o["late"] else "")),
                             tags=("late" if o["late"] else status_tag(o["status"]),))
