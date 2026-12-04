"""Staff front desk: document and NOC requests."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import frontdesk_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class DeskRequestsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._students = {}
        section_header(self, "Document Requests", "Bonafide, NOC and other certificates, from students or walk-ins.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Walk-in request", fonts)
        self.student_var, self.kind_var, self.purpose = tk.StringVar(), tk.StringVar(value=frontdesk_service.KINDS[0]), tk.StringVar()
        self.combo = ttk.Combobox(card, textvariable=self.student_var, state="readonly")
        form_row(card, fonts, 0, "Student", self.combo)
        form_row(card, fonts, 1, "Document", ttk.Combobox(card, textvariable=self.kind_var, values=frontdesk_service.KINDS, state="readonly"))
        form_row(card, fonts, 2, "Purpose", ttk.Entry(card, textvariable=self.purpose))
        ttk.Button(card, text="Add Request", style="Primary.TButton", command=self.on_add).grid(row=3, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Requests", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open requests only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "kind", "purpose", "status", "from"),
                                ("ID", "Student", "Document", "Purpose", "Status", "From"), (40, 120, 170, 130, 70, 60), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        bar2 = tk.Frame(panel, bg=COLORS["surface"])
        bar2.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(bar2, textvariable=self.note, width=22).pack(side="left")
        ttk.Label(bar2, text="Note (needed to reject)").pack(side="left", padx=4)
        for status in ("Rejected", "Issued", "Ready"):
            ttk.Button(bar2, text=f"Mark {status}", style="Primary.TButton" if status == "Ready" else "Secondary.TButton",
                       command=lambda s=status: self.on_status(s)).pack(side="right", padx=3)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Document Requests", str(e))
        except Exception as e:
            handle_unexpected_error("Document Requests", "desk_requests_ui", e)

    def on_add(self):
        def go():
            frontdesk_service.raise_request(self.kind_var.get(), self.purpose.get(), self._students.get(self.student_var.get()))
            self.purpose.set("")
        self._run(go)

    def on_status(self, status):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a request first.")
            return
        rid = self.tree.item(sel[0])["values"][0]
        def go():
            frontdesk_service.update_request(rid, status, self.note.get())
            self.note.set("")
        self._run(go)

    def refresh(self):
        self._students = {f"{s['name']} ({s['registration_number']})": s["student_id"] for s in frontdesk_service.student_options()}
        self.combo["values"] = list(self._students)
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in frontdesk_service.list_requests(self.open_only.get()):
            self.tree.insert("", "end", values=(r["request_id"], r["student_name"], r["kind"], r["purpose"], r["status"], r["source"]),
                             tags=(r["status"].lower() if r["status"] in ("Pending", "Ready", "Rejected") else "default",))
