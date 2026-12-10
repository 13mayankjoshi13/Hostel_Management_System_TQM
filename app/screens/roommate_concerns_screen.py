"""Warden: private roommate concerns raised by students."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from app.services import roommate_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class RoommateConcernsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Roommate Concerns", "Private concerns from shared rooms. The roommate is not told who raised it.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Concerns", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Unresolved only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "room", "roommates", "topic", "details", "status", "when"),
                                ("ID", "Raised by", "Room", "Roommate(s)", "Topic", "Details", "Status", "Raised"),
                                (36, 110, 56, 110, 100, 210, 90, 110), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("open", foreground=COLORS["warning"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        ttk.Button(actions, text="Acknowledge", style="Secondary.TButton", command=lambda: self.on_respond("Acknowledged")).pack(side="left")
        ttk.Button(actions, text="Mark Resolved", style="Primary.TButton", command=lambda: self.on_respond("Resolved")).pack(side="left", padx=8)

    def on_respond(self, status):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a concern first.")
            return
        note = simpledialog.askstring("Note for the student", "What did you do or what happens next?", parent=self)
        if note is None:
            return
        try:
            roommate_service.respond(self.tree.item(sel[0])["values"][0], status, note)
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Roommate Concerns", str(e))
        except Exception as e:
            handle_unexpected_error("Roommate Concerns", "roommate_respond_ui", e)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in roommate_service.list_concerns(self.open_only.get()):
            self.tree.insert("", "end", values=(c["concern_id"], c["student_name"], c["room_number"], c["roommates"] or "-", c["topic"],
                                                c["details"], c["status"], c["created_at"]),
                             tags=("open" if c["status"] == "Open" else "default",))
