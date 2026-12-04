"""Warden: room inspections."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from app.services import care_service, room_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, section_header, split_layout,
                       style_treeview_status_tags)


class InspectionScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._rooms = {}
        section_header(self, "Inspections", "Check rooms and keep track of the ones not visited lately.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Record an inspection", fonts)
        self.room_var, self.date_var = tk.StringVar(), tk.StringVar(value=date.today().isoformat())
        self.score_var, self.result_var = tk.StringVar(value="4"), tk.StringVar(value="Pass")
        self.combo = ttk.Combobox(card, textvariable=self.room_var, state="readonly")
        form_row(card, fonts, 0, "Room", self.combo)
        form_row(card, fonts, 1, "Date", ttk.Entry(card, textvariable=self.date_var))
        form_row(card, fonts, 2, "Cleanliness (1-5)", ttk.Combobox(card, textvariable=self.score_var, values=["1", "2", "3", "4", "5"], state="readonly"))
        form_row(card, fonts, 3, "Result", ttk.Combobox(card, textvariable=self.result_var, values=care_service.INSPECTION_RESULTS, state="readonly"))
        self.issues = tk.Text(card, height=3, width=28, wrap="word", font=fonts["body"], relief="solid", bd=1)
        form_row(card, fonts, 4, "Issues found", self.issues)
        ttk.Button(card, text="Save Inspection", style="Primary.TButton", command=self.on_save).grid(row=5, column=1, sticky="w", pady=(10, 0))
        self.due_label = tk.Label(card, text="", bg=card.cget("bg"), fg=COLORS["text_secondary"], font=fonts["label"], wraplength=300, justify="left")
        self.due_label.grid(row=6, column=0, columnspan=2, sticky="w", pady=(12, 0))
        panel = build_panel(right, "Recent inspections", fonts)
        self.tree = build_table(panel, ("room", "date", "score", "result", "issues"),
                                ("Room", "Date", "Cleanliness", "Result", "Issues"), (70, 90, 90, 110, 240), height=12)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("bad", foreground=COLORS["danger"])

    def on_save(self):
        try:
            care_service.record_inspection(self._rooms.get(self.room_var.get()), self.date_var.get(), self.score_var.get(),
                                           self.issues.get("1.0", "end"), self.result_var.get())
            self.issues.delete("1.0", "end")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Inspection", str(e))
        except Exception as e:
            handle_unexpected_error("Inspection", "inspection_ui", e)

    def refresh(self):
        self._rooms = {r["room_number"]: r["room_id"] for r in sorted(room_service.get_all_rooms(), key=lambda r: r["room_number"])}
        self.combo["values"] = list(self._rooms)
        late = care_service.rooms_not_inspected()
        self.due_label.config(text=(f"{len(late)} occupied room(s) not inspected in 14 days: " + ", ".join(r["room_number"] for r in late[:12])
                                    + ("..." if len(late) > 12 else "")) if late else "Every occupied room was inspected in the last 14 days.")
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i in care_service.list_inspections():
            self.tree.insert("", "end", values=(i["room_number"], i["inspected_on"], i["cleanliness"], i["result"], i["issues"] or "-"),
                             tags=("default" if i["result"] == "Pass" else "bad",))
