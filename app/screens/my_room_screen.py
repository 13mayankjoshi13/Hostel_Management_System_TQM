"""Student portal: the student's own room."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import renewal_service, student_portal_service
from app.utils.validation import ValidationError
from app.screens.calendar_widget import UpcomingList
from app.theme import COLORS, Card, section_header


class MyRoomScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "My Room", "Your current room allotment.", fonts)
        wrapper = tk.Frame(self, bg=COLORS["background"])
        wrapper.pack(fill="x", padx=28, pady=(18, 0))
        card = Card(wrapper, fit=True)
        card.pack(fill="x")
        tk.Label(card.body, text="Allotment", bg=COLORS["surface"], fg=COLORS["text_primary"],
                  font=fonts["section_title"]).pack(anchor="w", pady=(0, 8))
        self.panel = card.body
        self.rows = {}
        for key, label in (("room_number", "Room"), ("room_type", "Type"),
                            ("capacity", "Capacity"), ("allocated_at", "Allotted on")):
            row = tk.Frame(self.panel, bg=COLORS["surface"])
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, width=14, anchor="w", bg=COLORS["surface"],
                      fg=COLORS["text_secondary"], font=fonts["label"]).pack(side="left")
            value = tk.Label(row, text="", anchor="w", bg=COLORS["surface"],
                              fg=COLORS["text_primary"], font=fonts["body"])
            value.pack(side="left")
            self.rows[key] = value
        self.renew = Card(wrapper, fit=True)
        tk.Label(self.renew.body, text="Room renewal", bg=COLORS["surface"], fg=COLORS["text_primary"],
                 font=fonts["section_title"]).pack(anchor="w", pady=(0, 6))
        self.renew_text = tk.Label(self.renew.body, text="", anchor="w", justify="left", bg=COLORS["surface"], fg=COLORS["text_secondary"],
                                   font=fonts["body"], wraplength=720)
        self.renew_text.pack(fill="x")
        rbar = tk.Frame(self.renew.body, bg=COLORS["surface"])
        rbar.pack(fill="x", pady=(8, 0))
        ttk.Button(rbar, text="Keep My Room", style="Primary.TButton", command=lambda: self._answer("Keep")).pack(side="left")
        ttk.Button(rbar, text="Release My Room", style="Secondary.TButton", command=lambda: self._answer("Release")).pack(side="left", padx=8)
        up = self.up = Card(wrapper, fit=True)
        up.pack(fill="x", pady=(16, 0))
        tk.Label(up.body, text="Upcoming holidays and events", bg=COLORS["surface"], fg=COLORS["text_primary"],
                  font=fonts["section_title"]).pack(anchor="w", pady=(0, 8))
        self.upcoming = UpcomingList(up.body, fonts, limit=5)
        self.upcoming.pack(fill="x")
        self.message = tk.Label(self.panel, text="", anchor="w", bg=COLORS["surface"],
                                 fg=COLORS["text_secondary"], font=fonts["body"])
        self.message.pack(fill="x", pady=(6, 0))

    def _answer(self, choice):
        try:
            renewal_service.respond(choice)
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Room renewal", str(e))

    def refresh(self):
        info = renewal_service.my_renewal()
        if info:
            self.renew.pack(fill="x", pady=(16, 0), before=self.up)
            said = f"You answered: {info['choice']}. You can change it until the deadline." if info["choice"] else "You have not answered yet. If you do not answer, you keep your room."
            self.renew_text.configure(text=f"{info['term']}: answer by {info['deadline']}.\n{said}")
        else:
            self.renew.pack_forget()
        room = student_portal_service.my_room()
        for key, label in self.rows.items():
            label.configure(text=str(room[key]) if room else "—")
        self.message.configure(text="" if room else "No room has been allotted to you yet.")
        self.upcoming.refresh()
