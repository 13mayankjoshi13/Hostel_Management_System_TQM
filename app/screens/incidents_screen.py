"""Security Staff: incident reports."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import patrol_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class IncidentsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Incidents", "Report what happened and close it with the action taken.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Report an incident", fonts)
        self.loc, self.sev, self.desc = tk.StringVar(), tk.StringVar(value="Minor"), tk.StringVar()
        form_row(card, fonts, 0, "Location", ttk.Entry(card, textvariable=self.loc))
        form_row(card, fonts, 1, "Severity", ttk.Combobox(card, textvariable=self.sev, values=patrol_service.SEVERITIES, state="readonly"))
        form_row(card, fonts, 2, "What happened", ttk.Entry(card, textvariable=self.desc))
        ttk.Button(card, text="Report", style="Primary.TButton", command=self.on_report).grid(row=3, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Incidents", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "sev", "loc", "desc", "status", "when"), ("ID", "Severity", "Location", "What happened", "Status", "Reported"),
                                (40, 70, 100, 190, 70, 120), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("critical", foreground=COLORS["danger"])
        bar2 = tk.Frame(panel, bg=COLORS["surface"])
        bar2.pack(fill="x", pady=(10, 0))
        self.action = tk.StringVar()
        ttk.Entry(bar2, textvariable=self.action, width=34).pack(side="left")
        ttk.Button(bar2, text="Resolve", style="Primary.TButton", command=self.on_resolve).pack(side="left", padx=6)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Incidents", str(e))
        except Exception as e:
            handle_unexpected_error("Incidents", "incidents_ui", e)

    def on_report(self):
        def go():
            patrol_service.report_incident(self.loc.get(), self.sev.get(), self.desc.get())
            self.desc.set("")
        self._run(go)

    def on_resolve(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an incident first.")
            return
        iid = self.tree.item(sel[0])["values"][0]
        def go():
            patrol_service.resolve_incident(iid, self.action.get())
            self.action.set("")
        self._run(go)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i in patrol_service.list_incidents(self.open_only.get()):
            self.tree.insert("", "end", values=(i["incident_id"], i["severity"], i["location"], i["description"], i["status"], i["reported_at"]),
                             tags=("critical" if i["status"] == "Open" and i["severity"] != "Minor" else "default",))
