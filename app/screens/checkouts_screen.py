"""Warden: room checkout requests."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import checkout_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class CheckoutsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Checkouts", "Check the room and keys, then complete the checkout to free the room. The Accountant clears dues first.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Requests", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "room", "vacate", "reason", "dues", "status", "note"),
                                ("ID", "Student", "Room", "Vacating", "Reason", "Dues", "Status", "Note"), (40, 130, 60, 85, 170, 90, 80, 150), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("waiting", foreground=COLORS["warning"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(actions, textvariable=self.note, width=40).pack(side="left")
        ttk.Button(actions, text="Complete Checkout", style="Primary.TButton", command=self.on_complete).pack(side="left", padx=6)
        ttk.Button(actions, text="Decline", style="Secondary.TButton", command=self.on_decline).pack(side="left")
        tk.Label(panel, text="The note is what you checked (keys, room condition) or, for Decline, the reason.", bg=COLORS["surface"],
                 fg=COLORS["text_secondary"], font=fonts["small"]).pack(anchor="w", pady=(6, 0))

    def _act(self, fn):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return
        cid = self.tree.item(sel[0])["values"][0]
        try:
            fn(cid, self.note.get())
            self.note.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Checkouts", str(e))
        except Exception as e:
            handle_unexpected_error("Checkouts", "checkouts_ui", e)

    def on_complete(self):
        self._act(checkout_service.complete_checkout)

    def on_decline(self):
        self._act(checkout_service.decline_checkout)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in checkout_service.list_requests(self.open_only.get()):
            cleared = bool(r["dues_cleared_at"])
            dues = "Cleared" if cleared else ("Waiting" if r["status"] == "Requested" else "-")
            tag = "waiting" if r["status"] == "Requested" and not cleared else "default"
            self.tree.insert("", "end", values=(r["checkout_id"], r["student_name"], r["room_number"] or "-", r["vacate_on"], r["reason"],
                                                dues, r["status"], r["room_note"] or ""), tags=(tag,))
