"""Administrator: decide room change requests and move the student."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import roomchange_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class RoomChangesScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._rooms = {}
        section_header(self, "Room Changes", "Approve a request by choosing the new room; the student is moved at once.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Requests", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.pending = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Pending only", variable=self.pending, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "from", "to", "reason", "status", "when"),
                                ("ID", "Student", "From", "To", "Reason", "Status", "Asked"), (40, 130, 70, 70, 230, 80, 120), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.room_var, self.note = tk.StringVar(), tk.StringVar()
        self.room_combo = ttk.Combobox(actions, textvariable=self.room_var, state="readonly", width=24)
        self.room_combo.pack(side="left")
        ttk.Button(actions, text="Approve and Move", style="Primary.TButton", command=self.on_approve).pack(side="left", padx=6)
        ttk.Entry(actions, textvariable=self.note, width=22).pack(side="left", padx=(12, 4))
        ttk.Button(actions, text="Reject (needs reason)", style="Secondary.TButton", command=self.on_reject).pack(side="left")

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Room Changes", str(e))
        except Exception as e:
            handle_unexpected_error("Room Changes", "room_changes_ui", e)

    def on_approve(self):
        rid = self._selected()
        if rid is not None:
            self._run(lambda: roomchange_service.approve(rid, self._rooms.get(self.room_var.get())))

    def on_reject(self):
        rid = self._selected()
        if rid is not None:
            def go():
                roomchange_service.reject(rid, self.note.get())
                self.note.set("")
            self._run(go)

    def refresh(self):
        self._rooms = {f"{r['room_number']} ({r['room_type']}, {r['free']} free)": r["room_id"] for r in roomchange_service.vacant_rooms()}
        self.room_combo["values"] = list(self._rooms)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for q in roomchange_service.list_requests(self.pending.get()):
            self.tree.insert("", "end", values=(q["request_id"], q["student_name"], q["from_room"], q["to_room"] or "-", q["reason"], q["status"], q["created_at"]),
                             tags=("default",))
