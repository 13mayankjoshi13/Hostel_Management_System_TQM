"""Security Staff: found items and lost reports."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import lostfound_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class LostFoundScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Lost and Found", "Log items handed in, hand them back to the owner, and see what students report lost.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Log a found item", fonts)
        self.desc, self.loc = tk.StringVar(), tk.StringVar()
        form_row(card, fonts, 0, "Item", ttk.Entry(card, textvariable=self.desc))
        form_row(card, fonts, 1, "Found at", ttk.Entry(card, textvariable=self.loc))
        ttk.Button(card, text="Log Item", style="Primary.TButton", command=self.on_log).grid(row=2, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Entries", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "kind", "desc", "loc", "status", "by", "when"), ("ID", "Type", "Item", "Place", "Status", "Student", "Logged"),
                                (40, 50, 160, 100, 70, 110, 110), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("lost", foreground=COLORS["warning"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.student_var = tk.StringVar()
        self.combo = ttk.Combobox(actions, textvariable=self.student_var, state="readonly", width=26)
        self.combo.pack(side="left")
        ttk.Button(actions, text="Hand Back to Student", style="Primary.TButton", command=self.on_return).pack(side="left", padx=6)
        ttk.Button(actions, text="Close Entry", style="Secondary.TButton", command=self.on_close).pack(side="right")

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Lost and Found", str(e))
        except Exception as e:
            handle_unexpected_error("Lost and Found", "lost_found_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an entry first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_log(self):
        def go():
            lostfound_service.log_found(self.desc.get(), self.loc.get())
            self.desc.set("")
            self.loc.set("")
        self._run(go)

    def on_return(self):
        iid = self._selected()
        if iid is not None:
            self._run(lambda: lostfound_service.return_item(iid, self._students.get(self.student_var.get())))

    def on_close(self):
        iid = self._selected()
        if iid is not None:
            self._run(lambda: lostfound_service.close_item(iid))

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in lostfound_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i in lostfound_service.list_items(self.open_only.get()):
            self.tree.insert("", "end", values=(i["item_id"], i["kind"], i["description"], i["location"], i["status"], i["student_name"] or "-", i["created_at"]),
                             tags=("lost" if i["kind"] == "Lost" and i["status"] == "Open" else "default",))
