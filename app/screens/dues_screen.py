"""Accountant: who owes what, and the follow-up trail."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import finance_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class DuesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._rows = {}
        section_header(self, "Dues", "Fees and fines still unpaid, oldest first. Log every reminder you give.", fonts)
        wrapper = tk.Frame(self, bg=COLORS["background"])
        wrapper.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrapper, "Students who owe money", fonts)
        self.total = tk.Label(panel, text="", bg=COLORS["surface"], fg=COLORS["text_secondary"], font=fonts["label"])
        self.total.pack(anchor="e")
        self.tree = build_table(panel, ("student", "reg", "fees", "fines", "total", "overdue", "follow"),
                                ("Student", "Reg. No", "Fees", "Fines", "Total", "Days overdue", "Follow-ups"),
                                (150, 90, 90, 90, 100, 90, 80), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("late", foreground=COLORS["danger"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._history())
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.note_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.note_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(bar, text="Log Follow-up", style="Primary.TButton", command=self.on_log).pack(side="left")
        self.history = tk.Label(panel, text="Select a student to see earlier follow-ups.", bg=COLORS["surface"],
                                fg=COLORS["text_secondary"], font=fonts["small"], justify="left", anchor="w", wraplength=760)
        self.history.pack(fill="x", pady=(8, 0))

    def _selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None

    def _history(self):
        row = self._selected()
        if not row:
            return
        notes = finance_service.followups(row["student_id"])
        self.history.config(text="\n".join(f"{n['created_at'][:10]}  {n['followed_by']}: {n['note']}" for n in notes[:5])
                            or "No follow-ups yet.")

    def on_log(self):
        row = self._selected()
        if not row:
            messagebox.showerror("No Selection", "Select a student first.")
            return
        try:
            finance_service.log_followup(row["student_id"], self.note_var.get())
            self.note_var.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Dues", str(e))
        except Exception as e:
            handle_unexpected_error("Dues", "followup_ui", e)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)
        self._history()

    def _rebuild(self):
        self._rows = {}
        rows = finance_service.dues()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for d in rows:
            item = self.tree.insert("", "end", values=(d["student_name"], d["reg_no"], finance_service.rupees(d["fees_due"]),
                                                       finance_service.rupees(d["fines_due"]), finance_service.rupees(d["total_due"]),
                                                       d["days_overdue"], d["followups"]),
                                    tags=("late" if d["days_overdue"] > 30 else "default",))
            self._rows[item] = d
        self.total.config(text=f"{len(rows)} students owe {finance_service.rupees(sum(d['total_due'] for d in rows))}")
