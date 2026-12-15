"""The digital ID card: details on the left, QR on the right."""
import tkinter as tk

from app.theme import COLORS, chip
from app.utils import qr

_STATUS = {"In hostel": ("success", "success_soft"), "On leave": ("info", "info_soft"), "Out on pass": ("warning", "warning_soft"),
           "No room": ("danger", "danger_soft"), "Revoked": ("danger", "danger_soft")}


def build_id_card(parent, card, fonts, qr_size=130):
    frame = tk.Frame(parent, bg=COLORS["surface"])
    left = tk.Frame(frame, bg=COLORS["surface"])
    left.pack(side="left", fill="both", expand=True)
    tk.Label(left, text="HOSTEL IDENTITY CARD", bg=COLORS["surface"], fg=COLORS["accent"], font=fonts["small_bold"]).pack(anchor="w")
    tk.Label(left, text=card["name"], bg=COLORS["surface"], fg=COLORS["text_primary"], font=fonts["section_title"]).pack(anchor="w", pady=(2, 0))
    for label, value in (("Registration", card["registration_number"]), ("Room", card["room_number"] or "Not allocated"),
                         ("Block", card["block"] or "-")):
        row = tk.Frame(left, bg=COLORS["surface"])
        row.pack(anchor="w", pady=1)
        tk.Label(row, text=f"{label}:", width=12, anchor="w", bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=fonts["small"]).pack(side="left")
        tk.Label(row, text=value, bg=COLORS["surface"], fg=COLORS["text_primary"], font=fonts["body_bold"]).pack(side="left")
    fg, bg = _STATUS.get(card["status"], ("info", "info_soft"))
    chip(left, card["status"], COLORS[fg], COLORS[bg]).pack(anchor="w", pady=(8, 0))
    right = tk.Frame(frame, bg=COLORS["surface"])
    right.pack(side="right", padx=(16, 0))
    canvas = tk.Canvas(right, width=qr_size, height=qr_size, highlightthickness=0)
    canvas.pack()
    qr.draw(canvas, card["token"], qr_size)
    tk.Label(right, text=card["token"][-8:], bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=fonts["small"]).pack(pady=(4, 0))
    return frame
