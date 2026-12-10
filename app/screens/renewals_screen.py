"""Administrator: semester room renewal rounds."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import renewal_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class RenewalsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._round = None
        section_header(self, "Room Renewals", "Ask every hosteller to keep or release their room for the next term.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Open a round", fonts)
        self.term, self.deadline = tk.StringVar(), tk.StringVar()
        form_row(card, fonts, 0, "Term", ttk.Entry(card, textvariable=self.term))
        form_row(card, fonts, 1, "Deadline (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.deadline))
        ttk.Button(card, text="Open Round", style="Primary.TButton", command=self.on_open).grid(row=2, column=1, sticky="w", pady=(10, 0))
        self.status = tk.Label(left, text="", justify="left", anchor="w", bg=COLORS["background"], fg=COLORS["text_primary"],
                               font=fonts["body"], wraplength=360)
        self.status.pack(anchor="w", pady=(12, 8))
        self.close_btn = ttk.Button(left, text="Close Round and Release Rooms", style="Secondary.TButton", command=self.on_close)
        self.close_btn.pack(anchor="w")
        self.remind_btn = ttk.Button(left, text="Remind Students Who Have Not Replied", style="Secondary.TButton", command=self.on_remind)
        self.remind_btn.pack(anchor="w", pady=(8, 0))
        panel = build_panel(right, "Answers", fonts)
        self.tree = build_table(panel, ("student", "room", "answer", "when"), ("Student", "Room", "Answer", "Answered"), (160, 80, 100, 130), height=14)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("waiting", foreground=COLORS["warning"])
        self.tree.tag_configure("release", foreground=COLORS["danger"])

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Room Renewals", str(e))
        except Exception as e:
            handle_unexpected_error("Room Renewals", "renewals_ui", e)

    def on_open(self):
        def go():
            renewal_service.open_round(self.term.get(), self.deadline.get())
            self.term.set("")
            self.deadline.set("")
        self._run(go)

    def on_close(self):
        if not self._round:
            return
        if not messagebox.askyesno("Close round", "Rooms of students who chose Release will be freed now. Students who did not reply keep their rooms. Continue?"):
            return
        def go():
            r = renewal_service.close_round(self._round["round_id"])
            messagebox.showinfo("Round closed", f"{r['released']} released, {r['kept']} kept, {r['no_reply']} did not reply (rooms unchanged).")
        self._run(go)

    def on_remind(self):
        def go():
            r = renewal_service.remind_waiting()
            messagebox.showinfo("Reminders", f"{r['sent']} reminder(s) sent, {r['already_reminded']} already reminded today.")
        self._run(go)

    def refresh(self):
        try:
            auto = renewal_service.close_if_due()
        except ValidationError:
            auto = None
        if auto:
            messagebox.showinfo("Round closed", f"The deadline passed, so the round was closed: {auto['released']} released, {auto['kept']} kept, {auto['no_reply']} did not reply (rooms unchanged).")
        self._round = renewal_service.current_round()
        c = renewal_service.counts()
        if self._round:
            self.status.configure(text=f"{self._round['term']}: answers by {self._round['deadline']}.\n"
                                       f"{c['keep']} keep, {c['release']} release, {c['waiting']} not replied.")
            self.close_btn.state(["!disabled"])
            self.remind_btn.state(["!disabled"])
        else:
            self.status.configure(text="No round is open.")
            self.close_btn.state(["disabled"])
            self.remind_btn.state(["disabled"])
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in renewal_service.list_responses():
            tag = "waiting" if r["choice"] is None else "release" if r["choice"] == "Release" else "default"
            self.tree.insert("", "end", values=(r["student_name"], r["room_number"], r["choice"] or "Not replied", r["responded_at"] or "-"), tags=(tag,))
