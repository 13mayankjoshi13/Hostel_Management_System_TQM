"""Parent: leaves, outings, roll call, gate movements, complaints, health and discipline of the linked student."""
import tkinter as tk
from tkinter import ttk

from app.services import parent_service
from app.theme import COLORS, build_table, section_header, status_tag, style_treeview_status_tags

_SECTIONS = (
    ("leaves", "Leaves", ("from_date", "to_date", "reason", "status", "decision_note"), ("From", "To", "Reason", "Status", "Warden's note"), (90, 90, 200, 90, 160)),
    ("outings", "Outings", ("destination", "out_at", "return_by", "status", "late"), ("Destination", "Left", "Back by", "Status", "Late"), (140, 120, 120, 90, 50)),
    ("attendance", "Roll call", ("att_date", "status"), ("Date", "Status"), (120, 100)),
    ("gate", "Gate", ("logged_at", "direction", "late"), ("When", "Direction", "Late"), (160, 100, 60)),
    ("complaints", "Complaints", ("created_at", "category", "description", "status"), ("Raised", "Category", "Description", "Status"), (130, 100, 260, 90)),
    ("health", "Sick room", ("visited_at", "complaint", "outcome"), ("When", "Complaint", "Outcome"), (140, 200, 180)),
    ("certificates", "Medical certificates", ("from_date", "to_date", "reason"), ("From", "To", "Reason"), (100, 100, 280)),
    ("discipline", "Discipline", ("created_at", "category", "severity", "status", "action_taken"), ("Date", "Category", "Severity", "Status", "Action taken"), (130, 100, 80, 80, 200)),
)


class ParentActivityScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Activity", "Leaves, outings, roll call, gate, complaints and health records. Read only.", fonts)
        book = ttk.Notebook(self)
        book.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        self.trees = {}
        for key, title, cols, heads, widths in _SECTIONS:
            frame = tk.Frame(book, bg=COLORS["surface"])
            tree = build_table(frame, cols, heads, widths, height=12)
            tree.pack(fill="both", expand=True, padx=8, pady=8)
            style_treeview_status_tags(tree)
            book.add(frame, text=title)
            self.trees[key] = (tree, cols)

    def refresh(self):
        data = parent_service.activity()
        for key, (tree, cols) in self.trees.items():
            for r in tree.get_children():
                tree.delete(r)
            for row in data[key]:
                values = []
                for c in cols:
                    v = row.get(c)
                    values.append(("Yes" if v else "") if c == "late" else ("—" if v in (None, "") else v))
                status = row.get("status")
                tree.insert("", "end", values=values, tags=(status_tag(status) if status else "default",))
