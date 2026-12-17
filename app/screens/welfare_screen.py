"""Warden: welfare notes with follow-up dates."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import care_service, counselling_service, student_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class WelfareScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Welfare", "Private notes on students who need a check-in, with a follow-up date.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Add a note", fonts)
        self.student_var, self.follow_var = tk.StringVar(), tk.StringVar()
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        self.note = tk.Text(card, height=4, width=28, wrap="word", font=fonts["body"], relief="solid", bd=1)
        form_row(card, fonts, 1, "Note", self.note)
        form_row(card, fonts, 2, "Follow up on (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.follow_var))
        ttk.Button(card, text="Save Note", style="Primary.TButton", command=self.on_add).grid(row=3, column=1, sticky="w", pady=(10, 0))
        ttk.Button(card, text="Refer to Counsellor", style="Secondary.TButton", command=self.on_refer).grid(row=4, column=1, sticky="w", pady=(6, 0))
        panel = build_panel(right, "Notes", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open notes only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "note", "follow", "status"),
                                ("ID", "Student", "Note", "Follow up", "Status"), (40, 130, 260, 90, 70), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("due", foreground=COLORS["danger"])
        ttk.Button(panel, text="Mark Follow-up Done", style="Secondary.TButton", command=self.on_done).pack(anchor="e", pady=(10, 0))

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Welfare", str(e))
        except Exception as e:
            handle_unexpected_error("Welfare", "welfare_ui", e)

    def on_add(self):
        def go():
            care_service.add_note(self._students.get(self.student_var.get()), self.note.get("1.0", "end"), self.follow_var.get())
            self.note.delete("1.0", "end")
            self.follow_var.set("")
        self._run(go)

    def on_refer(self):
        def go():
            counselling_service.refer(self._students.get(self.student_var.get()), self.note.get("1.0", "end"))
            self.note.delete("1.0", "end")
            messagebox.showinfo("Welfare", "Referred. Only the counsellor sees the session itself.")
        self._run(go)

    def on_done(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a note first.")
            return
        nid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: care_service.mark_note_done(nid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in student_service.get_all_students()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for n in care_service.list_notes(self.open_only.get()):
            self.tree.insert("", "end", values=(n["note_id"], n["student_name"], n["note"], n["follow_up_date"] or "-", n["status"]),
                             tags=("due" if n["due"] else "default",))
