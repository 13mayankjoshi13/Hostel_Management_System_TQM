"""Counsellor: session queue (mode "sessions") and anonymous wellbeing trends (mode "trends")."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import counselling_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, keep_selection, kpi_row, section_header, style_treeview_status_tags


class CounsellingScreen(tk.Frame):
    def __init__(self, parent, fonts, mode="sessions"):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts, self.mode = fonts, mode
        wrap = tk.Frame(self, bg=COLORS["background"])
        if mode == "trends":
            section_header(self, "Wellbeing Trends", "Anonymous totals only. No student names appear here.", fonts)
            wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
            self.kpis = tk.Frame(wrap, bg=COLORS["background"])
            self.kpis.pack(fill="x")
            holder = tk.Frame(wrap, bg=COLORS["background"])
            holder.pack(fill="both", expand=True, pady=(4, 0))
            panel = build_panel(holder, "Requests by topic", fonts)
            self.tree = build_table(panel, ("topic", "n"), ("Topic", "Requests"), (260, 100), height=8)
            self.tree.pack(fill="both", expand=True)
            return
        section_header(self, "Counselling", "Private sessions. Notes here are visible only to you.", fonts)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrap, "Requests and sessions", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Open only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "student", "topic", "from", "message", "status", "when", "note"),
                                ("ID", "Student", "Topic", "From", "Message", "Status", "Scheduled", "Session note"),
                                (40, 120, 120, 60, 180, 80, 120, 160), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("new", foreground=COLORS["warning"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.entry = tk.StringVar()
        ttk.Entry(actions, textvariable=self.entry, width=40).pack(side="left")
        ttk.Button(actions, text="Schedule", style="Primary.TButton", command=lambda: self._act(counselling_service.schedule)).pack(side="left", padx=6)
        ttk.Button(actions, text="Complete", style="Secondary.TButton", command=lambda: self._act(counselling_service.complete)).pack(side="left")
        ttk.Button(actions, text="Decline", style="Secondary.TButton", command=lambda: self._act(counselling_service.decline)).pack(side="left", padx=6)
        tk.Label(panel, text="Schedule: type YYYY-MM-DD HH:MM. Complete: type the session note. Decline: type the reason.",
                 bg=COLORS["surface"], fg=COLORS["text_secondary"], font=fonts["small"]).pack(anchor="w", pady=(6, 0))

    def _act(self, fn):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a session first.")
            return
        try:
            fn(self.tree.item(sel[0])["values"][0], self.entry.get())
            self.entry.set("")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Counselling", str(e))
        except Exception as e:
            handle_unexpected_error("Counselling", "counselling_ui", e)

    def refresh(self):
        if self.mode == "trends":
            return self._trends()
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in counselling_service.list_sessions(self.open_only.get()):
            self.tree.insert("", "end", values=(r["session_id"], r["student_name"], r["topic"], r["source"], r["message"], r["status"],
                                                r["scheduled_at"] or "-", r["session_note"] or ""),
                             tags=("new" if r["status"] == "Requested" else "default",))

    def _trends(self):
        for child in self.kpis.winfo_children():
            child.destroy()
        t = counselling_service.trends()
        s = t["by_status"]
        a, b = COLORS["accent"], COLORS["accent_soft"]
        kpi_row(self.kpis, [("Last 30 days", str(t["last_30_days"]), "chat", a, b),
                            ("Waiting", str(s.get("Requested", 0)), "clipboard", COLORS["teal"], COLORS["teal_soft"]),
                            ("Completed", str(s.get("Completed", 0)), "chat", a, b),
                            ("Warden referrals", str(t["by_source"].get("Warden", 0)), "user", COLORS["teal"], COLORS["teal_soft"])],
                self.fonts).pack(fill="x", pady=(0, 10))
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in t["by_topic"]:
            self.tree.insert("", "end", values=(r["topic"], r["n"]))
