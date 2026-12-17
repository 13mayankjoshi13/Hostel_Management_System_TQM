"""Auditor screens: read-only compliance checks and the findings register."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import audit_findings_service as svc
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class AuditChecksScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Compliance Checks", "Automatic exception checks on fees, fines, deposits, stock and records. Read-only.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        top = tk.Frame(wrap, bg=COLORS["background"])
        top.pack(fill="x")
        panel = build_panel(top, "Checks", fonts)
        self.summary = build_table(panel, ("area", "check", "severity", "count"), ("Area", "Check", "Severity", "Exceptions"),
                                   (80, 330, 80, 90), height=8)
        self.summary.pack(fill="x")
        self.summary.tag_configure("hit", foreground=COLORS["danger"])
        holder = tk.Frame(wrap, bg=COLORS["background"])
        holder.pack(fill="both", expand=True, pady=(10, 0))
        panel2 = build_panel(holder, "Exceptions found", fonts)
        self.tree = build_table(panel2, ("area", "check", "severity", "ref", "what"), ("Area", "Check", "Severity", "Ref", "Record"),
                                (70, 230, 70, 50, 260), height=8)
        self.tree.pack(fill="both", expand=True)
        ttk.Button(panel2, text="Raise Finding From Selected", style="Primary.TButton", command=self.on_raise).pack(anchor="e", pady=(10, 0))

    def on_raise(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an exception first.")
            return
        area, check, severity, ref, what = self.tree.item(sel[0])["values"]
        try:
            svc.raise_finding(area, check, f"{what} (ref {ref}).", severity)
            messagebox.showinfo("Compliance Checks", "Finding added to the register.")
        except ValidationError as e:
            messagebox.showerror("Compliance Checks", str(e))
        except Exception as e:
            handle_unexpected_error("Compliance Checks", "audit_raise_ui", e)

    def refresh(self):
        for t in (self.summary, self.tree):
            for row in t.get_children():
                t.delete(row)
        for c in svc.check_summary():
            self.summary.insert("", "end", values=(c["area"], c["check"], c["severity"], c["count"]), tags=("hit" if c["count"] else "default",))
        for r in svc.run_checks():
            self.tree.insert("", "end", values=(r["area"], r["check"], r["severity"], r["ref"], r["what"]))


class AuditFindingsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Audit Findings", "Your register of issues. Close a finding once the fix is verified.", fonts)
        left, right = split_layout(self, 380)
        card = form_card(left, "New finding", fonts)
        self.area, self.sev = tk.StringVar(value=svc.AREAS[0]), tk.StringVar(value="Medium")
        self.title, self.details = tk.StringVar(), tk.StringVar()
        form_row(card, fonts, 0, "Area", ttk.Combobox(card, textvariable=self.area, values=svc.AREAS, state="readonly"))
        form_row(card, fonts, 1, "Severity", ttk.Combobox(card, textvariable=self.sev, values=svc.SEVERITIES, state="readonly"))
        form_row(card, fonts, 2, "Title", ttk.Entry(card, textvariable=self.title))
        form_row(card, fonts, 3, "Details", ttk.Entry(card, textvariable=self.details))
        ttk.Button(card, text="Add Finding", style="Primary.TButton", command=self.on_add).grid(row=4, column=1, sticky="w", pady=(10, 0))
        panel = build_panel(right, "Register", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "area", "sev", "title", "details", "status", "note"),
                                ("ID", "Area", "Severity", "Title", "Details", "Status", "Closing note"), (40, 65, 65, 150, 180, 60, 130), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        bar2 = tk.Frame(panel, bg=COLORS["surface"])
        bar2.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(bar2, textvariable=self.note, width=40).pack(side="left")
        ttk.Button(bar2, text="Close Finding", style="Primary.TButton", command=self.on_close).pack(side="left", padx=6)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Audit Findings", str(e))
        except Exception as e:
            handle_unexpected_error("Audit Findings", "audit_findings_ui", e)

    def on_add(self):
        def go():
            svc.raise_finding(self.area.get(), self.title.get(), self.details.get(), self.sev.get())
            self.title.set("")
            self.details.set("")
        self._run(go)

    def on_close(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a finding first.")
            return
        fid = self.tree.item(sel[0])["values"][0]

        def go():
            svc.close_finding(fid, self.note.get())
            self.note.set("")
        self._run(go)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for f in svc.list_findings(self.open_only.get()):
            self.tree.insert("", "end", values=(f["finding_id"], f["area"], f["severity"], f["title"], f["details"], f["status"], f["closing_note"] or ""))
