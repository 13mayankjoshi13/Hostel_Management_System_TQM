"""Security: verify a student's digital ID at the gate, mess or other hostel facilities."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import id_card_service
from app.screens.id_card_widget import build_id_card
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, Card, section_header


class IdVerifyScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "ID Verify", "Scan the student's QR (a scanner types it for you) or type the registration number.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        bar = tk.Frame(wrap, bg=COLORS["background"])
        bar.pack(fill="x")
        self.code = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.code, width=46)
        entry.pack(side="left")
        entry.bind("<Return>", lambda e: self.on_verify())
        self.entry = entry
        ttk.Button(bar, text="Verify", style="Primary.TButton", command=self.on_verify).pack(side="left", padx=8)
        self.result = Card(wrap, fit=True)
        self.result.pack(fill="x", pady=(14, 0))
        self.verdict = tk.Label(self.result.body, text="Waiting for a scan.", anchor="w", bg=COLORS["surface"], fg=COLORS["text_secondary"], font=fonts["section_title"])
        self.verdict.pack(fill="x")
        self.holder = tk.Frame(self.result.body, bg=COLORS["surface"])
        self.holder.pack(fill="x", pady=(8, 0))

    def on_verify(self):
        for w in self.holder.winfo_children():
            w.destroy()
        try:
            card = id_card_service.verify(self.code.get())
        except ValidationError as e:
            self.verdict.configure(text=f"NOT VALID: {e}", fg=COLORS["danger"])
            return
        except Exception as e:
            handle_unexpected_error("ID Verify", "id_verify_ui", e)
            return
        self.verdict.configure(text="VALID" if card["valid"] else f"NOT VALID: {card['status']}",
                               fg=COLORS["success"] if card["valid"] else COLORS["danger"])
        build_id_card(self.holder, card, self.fonts, 110).pack(fill="x")
        self.code.set("")
        self.entry.focus_set()

    def refresh(self):
        self.entry.focus_set()
