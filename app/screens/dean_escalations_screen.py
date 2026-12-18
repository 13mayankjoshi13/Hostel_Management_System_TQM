"""Head Warden: decide on matters escalated by the Warden."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import dean_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class DeanEscalationsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Escalations", "Matters the Warden has sent up for your decision.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Matters", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Awaiting decision only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "kind", "title", "details", "by", "status", "note"),
                                ("ID", "Kind", "Title", "Details", "Raised by", "Status", "Your note"), (40, 110, 150, 230, 80, 80, 150), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(actions, textvariable=self.note, width=40).pack(side="left")
        for text, style in (("Approve", "Primary.TButton"), ("Reject", "Secondary.TButton"), ("Return", "Secondary.TButton")):
            ttk.Button(actions, text=text, style=style, command=lambda d=text: self._act(d)).pack(side="left", padx=(6, 0))
        tk.Label(panel, text="A note is required. Return sends the matter back to the Warden for more detail.", bg=COLORS["surface"],
                 fg=COLORS["text_secondary"], font=fonts["small"]).pack(anchor="w", pady=(6, 0))

    def _act(self, decision):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a matter first.")
            return
        try:
            dean_service.decide(self.tree.item(sel[0])["values"][0], decision, self.note.get())
            self.note.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Escalations", str(e))
        except Exception as e:
            handle_unexpected_error("Escalations", "escalations_ui", e)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in dean_service.list_escalations(self.open_only.get()):
            self.tree.insert("", "end", values=(r["escalation_id"], r["kind"], r["title"], r["details"], r["raised_by"],
                                                r["status"], r["decision_note"] or ""))
