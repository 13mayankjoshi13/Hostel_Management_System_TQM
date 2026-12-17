"""Mess Committee screens: menu polls, meetings and anonymous meal comments."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import committee_service, mess_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class _Base(tk.Frame):
    title = ""

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror(self.title, str(e))
        except Exception as e:
            handle_unexpected_error(self.title, "committee_ui", e)

    def _selected(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a row first.")
            return None
        return tree.item(sel[0])["values"][0]

    def refresh(self):
        keep_selection(self.tree, self._rebuild)


class MenuPollsScreen(_Base):
    title = "Menu Polls"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Menu Polls", "Ask residents to choose between dishes. Results are counted live.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "New poll", fonts)
        self.q, self.meal = tk.StringVar(), tk.StringVar(value=mess_service.MEALS[0])
        self.opts = [tk.StringVar() for _ in range(4)]
        form_row(card, fonts, 0, "Question", ttk.Entry(card, textvariable=self.q))
        form_row(card, fonts, 1, "Meal", ttk.Combobox(card, textvariable=self.meal, values=mess_service.MEALS, state="readonly"))
        for i, v in enumerate(self.opts):
            form_row(card, fonts, 2 + i, f"Option {i + 1}", ttk.Entry(card, textvariable=v))
        ttk.Button(card, text="Start Poll", style="Primary.TButton", command=self.on_create).grid(row=6, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Polls", fonts)
        self.tree = build_table(panel, ("id", "question", "meal", "status", "result"), ("ID", "Question", "Meal", "Status", "Votes"),
                                (40, 200, 80, 70, 220), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        ttk.Button(panel, text="Close Poll", style="Secondary.TButton",
                   command=lambda: self._close()).pack(anchor="e", pady=(10, 0))

    def on_create(self):
        def go():
            committee_service.create_poll(self.q.get(), self.meal.get(), [v.get() for v in self.opts])
            self.q.set("")
            for v in self.opts:
                v.set("")
        self._run(go)

    def _close(self):
        pid = self._selected(self.tree)
        if pid is not None:
            self._run(lambda: committee_service.close_poll(pid))

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for p in committee_service.list_polls():
            result = ", ".join(f"{o['label']}: {o['votes']}" for o in p["options"])
            self.tree.insert("", "end", values=(p["poll_id"], p["question"], p["meal"], p["status"], f"{result} ({p['total']} votes)"))


class CommitteeMeetingsScreen(_Base):
    title = "Meetings"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Meetings", "Schedule committee meetings and keep the minutes.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Schedule", fonts)
        self.day, self.agenda = tk.StringVar(), tk.StringVar()
        form_row(card, fonts, 0, "Date (YYYY-MM-DD)", ttk.Entry(card, textvariable=self.day))
        form_row(card, fonts, 1, "Agenda", ttk.Entry(card, textvariable=self.agenda))
        ttk.Button(card, text="Schedule Meeting", style="Primary.TButton", command=self.on_add).grid(row=2, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Meetings", fonts)
        self.tree = build_table(panel, ("id", "date", "agenda", "status", "minutes"), ("ID", "Date", "Agenda", "Status", "Minutes"),
                                (40, 85, 190, 70, 220), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.minutes = tk.StringVar()
        ttk.Entry(bar, textvariable=self.minutes, width=38).pack(side="left")
        ttk.Button(bar, text="Save Minutes", style="Primary.TButton", command=self.on_minutes).pack(side="left", padx=6)
        ttk.Button(bar, text="Cancel Meeting", style="Secondary.TButton", command=self.on_cancel).pack(side="left")

    def on_add(self):
        def go():
            committee_service.schedule_meeting(self.day.get(), self.agenda.get())
            self.day.set("")
            self.agenda.set("")
        self._run(go)

    def on_minutes(self):
        mid = self._selected(self.tree)
        if mid is not None:
            def go():
                committee_service.record_minutes(mid, self.minutes.get())
                self.minutes.set("")
            self._run(go)

    def on_cancel(self):
        mid = self._selected(self.tree)
        if mid is not None:
            self._run(lambda: committee_service.cancel_meeting(mid))

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for m in committee_service.list_meetings():
            self.tree.insert("", "end", values=(m["meeting_id"], m["meeting_on"], m["agenda"], m["status"], m["minutes"] or ""))


class MealCommentsScreen(_Base):
    title = "Meal Comments"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Meal Comments", "What residents wrote about meals in the last 14 days. Names are not shown.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Comments, lowest ratings first", fonts)
        self.tree = build_table(panel, ("date", "meal", "rating", "comment"), ("Date", "Meal", "Rating", "Comment"), (90, 80, 60, 420), height=12)
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("low", foreground=COLORS["danger"])

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for c in committee_service.meal_comments():
            self.tree.insert("", "end", values=(c["menu_date"], c["meal"], c["rating"], c["comment"]), tags=("low" if c["rating"] <= 2 else "default",))
