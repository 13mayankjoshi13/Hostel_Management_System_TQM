"""Student: raise a private concern about the shared room."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import roommate_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class MyRoommateScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Roommate Concerns", "Tell the Warden privately. Your roommate is not told who raised it.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Raise a concern", fonts)
        self.topic, self.details = tk.StringVar(value=roommate_service.TOPICS[0]), tk.StringVar()
        form_row(card, fonts, 0, "Topic", ttk.Combobox(card, textvariable=self.topic, values=roommate_service.TOPICS, state="readonly"))
        form_row(card, fonts, 1, "What is happening", ttk.Entry(card, textvariable=self.details))
        ttk.Button(card, text="Send to Warden", style="Primary.TButton", command=self.on_send).grid(row=2, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "My concerns", fonts)
        self.tree = build_table(panel, ("id", "topic", "details", "status", "note"), ("ID", "Topic", "Details", "Status", "Warden's note"),
                                (36, 100, 200, 90, 180), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        ttk.Button(panel, text="Withdraw Selected", style="Secondary.TButton", command=self.on_withdraw).pack(anchor="e", pady=(10, 0))

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Roommate Concerns", str(e))
        except Exception as e:
            handle_unexpected_error("Roommate Concerns", "my_roommate_ui", e)

    def on_send(self):
        def go():
            roommate_service.raise_concern(self.topic.get(), self.details.get())
            self.details.set("")
        self._run(go)

    def on_withdraw(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a concern first.")
            return
        cid = self.tree.item(sel[0])["values"][0]
        self._run(lambda: roommate_service.withdraw(cid))

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in roommate_service.my_concerns():
            self.tree.insert("", "end", values=(c["concern_id"], c["topic"], c["details"], c["status"], c["warden_note"] or "-"), tags=("default",))
