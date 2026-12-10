"""Security Staff: check an outing pass at the gate, let the student out and in."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import outing_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, section_header, split_layout,
                       style_treeview_status_tags)


class PassCheckScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "QR Gate Verification", "Scan the approved outing QR with a scanner, or enter its token. A scanner types the token into this field.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Check a pass", fonts)
        self.number, self.code = tk.StringVar(), tk.StringVar()
        form_row(card, fonts, 0, "QR token / Pass number", ttk.Entry(card, textvariable=self.number))
        form_row(card, fonts, 1, "Verification code (manual fallback)", ttk.Entry(card, textvariable=self.code))
        ttk.Button(card, text="Check", style="Secondary.TButton", command=self.on_check).grid(row=2, column=1, sticky="w", pady=(10, 0))
        self.detail = tk.Label(left, text="", justify="left", anchor="w", bg=COLORS["background"], fg=COLORS["text_primary"],
                               font=fonts["body"], wraplength=360)
        self.detail.pack(anchor="w", pady=(12, 8))
        bar = tk.Frame(left, bg=COLORS["background"])
        bar.pack(anchor="w")
        ttk.Button(bar, text="Let Out", style="Primary.TButton", command=self.on_out).pack(side="left")
        ttk.Button(bar, text="Let In", style="Primary.TButton", command=self.on_in).pack(side="left", padx=6)
        panel = build_panel(right, "Today's passes", fonts)
        self.tree = build_table(panel, ("pass", "student", "dest", "leave", "back", "status"),
                                ("Pass", "Student", "Destination", "Leave", "Return by", "Status"), (110, 110, 100, 110, 110, 80), height=14)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("overdue", foreground=COLORS["danger"])

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Pass Check", str(e))
        except Exception as e:
            handle_unexpected_error("Pass Check", "pass_check_ui", e)

    def on_check(self):
        def go():
            token = self.number.get().strip()
            o = outing_service.find_qr(token) if len(token) >= 20 and not self.code.get().strip() else outing_service.find_pass(token, self.code.get())
            self.detail.configure(text=f"{o['student_name']} ({o['registration_number']})\n{o['destination']}\n"
                                       f"Leave {o['out_at']}, back by {o['return_by']}\nStatus: {o['status']}")
        self._run(go)

    def on_out(self):
        def go():
            token = self.number.get().strip()
            if len(token) >= 20 and not self.code.get().strip(): outing_service.mark_left_qr(token)
            else: outing_service.mark_left(token, self.code.get())
            self.detail.configure(text="Marked out. Gate log updated.")
        self._run(go)

    def on_in(self):
        def go():
            token = self.number.get().strip()
            late = outing_service.mark_returned_qr(token) if len(token) >= 20 and not self.code.get().strip() else outing_service.mark_returned(token, self.code.get())
            self.detail.configure(text="Returned LATE. Recorded for the Warden." if late else "Returned on time. Gate log updated.")
        self._run(go)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in outing_service.todays_passes():
            self.tree.insert("", "end", values=(r["pass_number"], r["student_name"], r["destination"], r["out_at"], r["return_by"],
                                                "OVERDUE" if r["overdue"] else r["status"]), tags=("overdue" if r["overdue"] else "default",))
