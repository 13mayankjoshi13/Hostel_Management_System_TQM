"""Accountant: who owes what, and the follow-up trail."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import checkout_service, finance_service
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
        self.tree = build_table(panel, ("student", "reg", "fees", "fines", "total", "overdue", "follow", "reminded"),
                                ("Student", "Reg. No", "Fees", "Fines", "Total", "Days overdue", "Follow-ups", "Last reminder"),
                                (140, 80, 80, 80, 90, 85, 75, 95), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("late", foreground=COLORS["danger"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._history())
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.note_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.note_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(bar, text="Log Follow-up", style="Primary.TButton", command=self.on_log).pack(side="left")
        bar2 = tk.Frame(panel, bg=COLORS["surface"])
        bar2.pack(fill="x", pady=(8, 0))
        ttk.Button(bar2, text="Send Reminder to Selected", style="Secondary.TButton", command=self.on_remind).pack(side="left", padx=(0, 8))
        ttk.Button(bar2, text="Remind All Overdue", style="Secondary.TButton", command=self.on_remind_all).pack(side="left")
        co = build_panel(wrapper, "Students leaving the hostel: clear dues", fonts)
        self.co_tree = build_table(co, ("id", "student", "reg", "vacate", "owed", "state"),
                                   ("ID", "Student", "Reg. No", "Vacating", "Owes", "Dues check"), (40, 150, 90, 90, 90, 100), height=3)
        self.co_tree.pack(fill="x")
        style_treeview_status_tags(self.co_tree)
        ttk.Button(co, text="Mark Dues Cleared", style="Primary.TButton", command=self.on_clear).pack(anchor="e", pady=(8, 0))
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

    def on_remind(self):
        row = self._selected()
        if not row:
            messagebox.showerror("No Selection", "Select a student first.")
            return
        try:
            finance_service.send_reminder(row["student_id"])
            self.refresh()
            messagebox.showinfo("Reminder sent", f"{row['student_name']} will see it in My Notices (and their parent in Notices and Events).")
        except ValidationError as e:
            messagebox.showerror("Dues", str(e))
        except Exception as e:
            handle_unexpected_error("Dues", "reminder_ui", e)

    def on_remind_all(self):
        if not messagebox.askyesno("Remind all overdue", "Send a reminder to every student who is past a due date and has not been reminded today?"):
            return
        try:
            result = finance_service.send_reminders_overdue()
            self.refresh()
            messagebox.showinfo("Reminders", f"{result['sent']} sent. {result['already_reminded']} already reminded today.")
        except ValidationError as e:
            messagebox.showerror("Dues", str(e))
        except Exception as e:
            handle_unexpected_error("Dues", "reminder_all_ui", e)

    def on_clear(self):
        sel = self.co_tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a leaving student first.")
            return
        try:
            checkout_service.clear_dues(self.co_tree.item(sel[0])["values"][0])
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Dues", str(e))
        except Exception as e:
            handle_unexpected_error("Dues", "clear_dues_ui", e)

    def refresh(self):
        keep_selection(self.co_tree, self._rebuild_checkouts)
        keep_selection(self.tree, self._rebuild)
        self._history()

    def _rebuild_checkouts(self):
        for row in self.co_tree.get_children():
            self.co_tree.delete(row)
        for r in checkout_service.pending_dues():
            self.co_tree.insert("", "end", values=(r["checkout_id"], r["student_name"], r["reg_no"], r["vacate_on"], finance_service.rupees(r["owed"]),
                                                   "Cleared" if r["dues_cleared_at"] else "Pending"), tags=("default",))

    def _rebuild(self):
        self._rows = {}
        rows = finance_service.dues()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for d in rows:
            item = self.tree.insert("", "end", values=(d["student_name"], d["reg_no"], finance_service.rupees(d["fees_due"]),
                                                       finance_service.rupees(d["fines_due"]), finance_service.rupees(d["total_due"]),
                                                       d["days_overdue"], d["followups"], d["last_reminder"] or "-"),
                                    tags=("late" if d["days_overdue"] > 30 else "default",))
            self._rows[item] = d
        self.total.config(text=f"{len(rows)} students owe {finance_service.rupees(sum(d['total_due'] for d in rows))}")
