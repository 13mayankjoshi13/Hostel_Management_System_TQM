"""Security Staff: patrol rounds by checkpoint."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import patrol_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class PatrolScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Patrol", "Log each checkpoint as you pass it. Checkpoints not covered today stay highlighted.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Log a round", fonts)
        self.cp, self.result, self.note = tk.StringVar(), tk.StringVar(value=patrol_service.RESULTS[0]), tk.StringVar()
        form_row(card, fonts, 0, "Checkpoint", ttk.Combobox(card, textvariable=self.cp, values=patrol_service.CHECKPOINTS, state="readonly"))
        form_row(card, fonts, 1, "Result", ttk.Combobox(card, textvariable=self.result, values=patrol_service.RESULTS, state="readonly"))
        form_row(card, fonts, 2, "Note", ttk.Entry(card, textvariable=self.note))
        ttk.Button(card, text="Log Round", style="Primary.TButton", command=self.on_log).grid(row=3, column=1, sticky="w", pady=(10, 0))
        cover = build_panel(left, "Today's coverage", fonts)
        self.cover = build_table(cover, ("cp", "last"), ("Checkpoint", "Last round today"), (150, 150), height=8)
        self.cover.pack(fill="both", expand=True)
        style_treeview_status_tags(self.cover)
        self.cover.tag_configure("todo", foreground=COLORS["danger"])
        panel = build_panel(right, "Recent rounds", fonts)
        self.tree = build_table(panel, ("when", "cp", "result", "note", "by"), ("When", "Checkpoint", "Result", "Note", "By"), (120, 120, 80, 170, 90), height=14)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("issue", foreground=COLORS["danger"])

    def on_log(self):
        try:
            patrol_service.log_round(self.cp.get(), self.result.get(), self.note.get())
            self.note.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Patrol", str(e))
        except Exception as e:
            handle_unexpected_error("Patrol", "patrol_ui", e)

    def refresh(self):
        for t in (self.cover, self.tree):
            for row in t.get_children():
                t.delete(row)
        for c in patrol_service.checkpoints_today():
            self.cover.insert("", "end", values=(c["checkpoint"], c["last"] or "Not yet"), tags=("default" if c["last"] else "todo",))
        for r in patrol_service.list_rounds():
            self.tree.insert("", "end", values=(r["done_at"], r["checkpoint"], r["result"], r["note"] or "-", r["done_by"]),
                             tags=("issue" if r["result"] == "Issue found" else "default",))
