"""Inspector: record visits and verify follow-ups. Warden: corrective actions."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from app.services import inspector_service as svc
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, section_header, style_treeview_status_tags


class _Base(tk.Frame):
    title = ""

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror(self.title, str(e))
        except Exception as e:
            handle_unexpected_error(self.title, "inspector_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an action first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def refresh(self):
        keep_selection(self.tree, self._rebuild)


class InspectionVisitsScreen(_Base):
    title = "Inspection Visits"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Inspection Visits", "Record a Fire, Health or University inspection. Failed items go to the Warden as corrective actions.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        form = build_panel(wrap, "New inspection", fonts)
        top = tk.Frame(form, bg=COLORS["surface"])
        top.pack(fill="x")
        self.kind, self.day, self.summary = tk.StringVar(value="Fire"), tk.StringVar(value=date.today().isoformat()), tk.StringVar()
        cb = ttk.Combobox(top, textvariable=self.kind, values=list(svc.CHECKLISTS), state="readonly", width=12)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self._build_checklist())
        ttk.Entry(top, textvariable=self.day, width=12).pack(side="left", padx=6)
        ttk.Entry(top, textvariable=self.summary, width=46).pack(side="left")
        ttk.Button(top, text="Record Inspection", style="Primary.TButton", command=self.on_record).pack(side="left", padx=8)
        self.grid_frame = tk.Frame(form, bg=COLORS["surface"])
        self.grid_frame.pack(fill="x", pady=(8, 0))
        self.rows = []
        self._build_checklist()
        holder = tk.Frame(wrap, bg=COLORS["background"])
        holder.pack(fill="both", expand=True, pady=(10, 0))
        panel = build_panel(holder, "Past visits", fonts)
        self.tree = build_table(panel, ("id", "kind", "date", "result", "open", "summary"), ("ID", "Kind", "Date", "Result", "Open actions", "Summary"),
                                (40, 80, 90, 90, 90, 320), height=5)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)

    def _build_checklist(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.rows = []
        for i, item in enumerate(svc.checklist(self.kind.get())):
            outcome, remark = tk.StringVar(value="Pass"), tk.StringVar()
            tk.Label(self.grid_frame, text=item, bg=COLORS["surface"], fg=COLORS["text_primary"], font=self.fonts["body"], anchor="w", width=44).grid(row=i, column=0, sticky="w")
            ttk.Combobox(self.grid_frame, textvariable=outcome, values=svc.OUTCOMES, state="readonly", width=6).grid(row=i, column=1, padx=6, pady=1)
            ttk.Entry(self.grid_frame, textvariable=remark, width=40).grid(row=i, column=2, pady=1)
            self.rows.append((outcome, remark))

    def on_record(self):
        def go():
            svc.record_visit(self.kind.get(), self.day.get(), self.summary.get(), [(o.get(), r.get()) for o, r in self.rows])
            self.summary.set("")
            self._build_checklist()
        self._run(go)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for v in svc.list_visits():
            self.tree.insert("", "end", values=(v["visit_id"], v["kind"], v["visited_on"], v["result"], v["open_actions"], v["summary"]))


class InspectorFollowupsScreen(_Base):
    title = "Follow-ups"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Follow-ups", "Check what the Warden fixed. Verify it, or reopen it with a note.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Corrective actions", fonts)
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(panel, text="Not yet verified only", variable=self.open_only, command=self.refresh).pack(anchor="w", pady=(0, 8))
        self.tree = build_table(panel, ("id", "kind", "what", "due", "status", "warden", "verify"),
                                ("ID", "Kind", "Action", "Due", "Status", "Warden note", "Your note"), (40, 70, 230, 85, 75, 150, 130), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(bar, textvariable=self.note, width=40).pack(side="left")
        ttk.Button(bar, text="Verify", style="Primary.TButton", command=lambda: self._step(svc.verify)).pack(side="left", padx=6)
        ttk.Button(bar, text="Reopen", style="Secondary.TButton", command=lambda: self._step(svc.reopen)).pack(side="left")

    def _step(self, fn):
        aid = self._selected()
        if aid is not None:
            def go():
                fn(aid, self.note.get())
                self.note.set("")
            self._run(go)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for a in svc.followups(self.open_only.get()):
            self.tree.insert("", "end", values=(a["action_id"], a["kind"], a["description"], a["due_on"], a["status"], a["warden_note"] or "", a["verify_note"] or ""))


class CorrectiveActionsScreen(_Base):
    title = "Corrective Actions"

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        section_header(self, "Corrective Actions", "Fixes the Fire, Health and University inspectors asked for.", fonts)
        wrap = tk.Frame(self, bg=COLORS["background"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "To fix", fonts)
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(panel, text="Still to fix only", variable=self.open_only, command=self.refresh).pack(anchor="w", pady=(0, 8))
        self.tree = build_table(panel, ("id", "kind", "what", "due", "status", "inspector"), ("ID", "Kind", "Action", "Due", "Status", "Inspector note"),
                                (40, 70, 260, 85, 75, 200), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("late", foreground=COLORS["danger"])
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.note = tk.StringVar()
        ttk.Entry(bar, textvariable=self.note, width=44).pack(side="left")
        ttk.Button(bar, text="Mark Done", style="Primary.TButton", command=self.on_done).pack(side="left", padx=6)
        tk.Label(panel, text="Write what you did, then Mark Done. The inspector verifies it.", bg=COLORS["surface"],
                 fg=COLORS["text_secondary"], font=fonts["small"]).pack(anchor="w", pady=(6, 0))

    def on_done(self):
        aid = self._selected()
        if aid is not None:
            def go():
                svc.mark_done(aid, self.note.get())
                self.note.set("")
            self._run(go)

    def _rebuild(self):
        today = date.today().isoformat()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for a in svc.list_actions(self.open_only.get()):
            late = a["status"] in ("Open", "Reopened") and a["due_on"] < today
            self.tree.insert("", "end", values=(a["action_id"], a["kind"], a["description"], a["due_on"], a["status"], a["verify_note"] or ""),
                             tags=("late" if late else "default",))
