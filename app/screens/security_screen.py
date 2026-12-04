"""Super Admin security centre."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import security_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, keep_selection, kpi_row, section_header,
                       style_treeview_status_tags)


class SecurityScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._rows = {}
        section_header(self, "Security", "Locked accounts, password resets and suspicious activity.", fonts)
        self.kpis = tk.Frame(self, bg=COLORS["background"])
        self.kpis.pack(fill="x", padx=28, pady=(0, 12))
        wrapper = tk.Frame(self, bg=COLORS["background"])
        wrapper.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        top = tk.Frame(wrapper, bg=COLORS["background"])
        top.pack(fill="both", expand=True)
        accounts = build_panel(top, "Accounts", fonts)
        self.tree = build_table(accounts, ("username", "role", "status", "failed", "state"),
                                ("Username", "Role", "Status", "Failed tries", "State"), (150, 130, 80, 80, 140), height=8)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("bad", foreground=COLORS["danger"])
        bar = tk.Frame(accounts, bg=COLORS["surface"])
        bar.pack(anchor="e", pady=(10, 0))
        for text, style, cmd in (("Unlock", "Secondary.TButton", self.on_unlock),
                                 ("Disable / Enable", "Secondary.TButton", self.on_toggle),
                                 ("Issue temporary password", "Primary.TButton", self.on_reset)):
            ttk.Button(bar, text=text, style=style, command=cmd).pack(side="left", padx=(0, 8))
        bottom = tk.Frame(wrapper, bg=COLORS["background"])
        bottom.pack(fill="both", expand=True, pady=(12, 0))
        events = build_panel(bottom, "Recent security events", fonts)
        self.events = build_table(events, ("time", "action", "user", "status", "details"),
                                  ("Time", "Action", "User", "Status", "Details"), (140, 110, 90, 70, 300), height=6)
        self.events.pack(fill="both", expand=True)
        style_treeview_status_tags(self.events)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an account first.")
            return None
        return self._rows[sel[0]]

    def _run(self, fn, ok=None):
        try:
            result = fn()
            self.refresh()
            if ok:
                messagebox.showinfo("Security", ok(result))
        except ValidationError as e:
            messagebox.showerror("Security", str(e))
        except Exception as e:
            handle_unexpected_error("Security", "security_ui", e)

    def on_unlock(self):
        u = self._selected()
        if u:
            self._run(lambda: security_service.unlock(u["user_id"]), lambda _: f"'{u['username']}' unlocked.")

    def on_toggle(self):
        u = self._selected()
        if u:
            self._run(lambda: security_service.set_enabled(u["user_id"], u["status"] == "Disabled"),
                      lambda _: f"'{u['username']}' is now {'enabled' if u['status'] == 'Disabled' else 'disabled'}.")

    def on_reset(self):
        u = self._selected()
        if u and messagebox.askyesno("Temporary password", f"Issue a temporary password to '{u['username']}'?"):
            self._run(lambda: security_service.force_reset(u["user_id"]),
                      lambda t: f"Temporary password for '{u['username']}':\n\n{t}\n\nThey must change it at next login.")

    def refresh(self):
        s = security_service.summary()
        for w in self.kpis.winfo_children():
            w.destroy()
        items = [("Accounts", str(s["accounts"]), "users", COLORS["info"], COLORS["info_soft"]),
                 ("Locked now", str(s["locked"]), "key", COLORS["danger"], COLORS["pink_soft"]),
                 ("Disabled", str(s["disabled"]), "gear", COLORS["orange"], COLORS["orange_soft"]),
                 ("Failed logins", str(s["failed_logins"]), "bug", COLORS["pink"], COLORS["pink_soft"])]
        kpi_row(self.kpis, items, self.fonts).pack(fill="x")
        keep_selection(self.tree, self._rebuild)
        for row in self.events.get_children():
            self.events.delete(row)
        for e in security_service.recent_events(60):
            self.events.insert("", "end", values=(e.get("timestamp", ""), e.get("action", ""), e.get("user", ""),
                                                  e.get("status", ""), e.get("details", "")), tags=("default",))

    def _rebuild(self):
        self._rows = {}
        for row in self.tree.get_children():
            self.tree.delete(row)
        for a in security_service.list_accounts():
            state = "Locked" if a["locked"] else ("Must change password" if a["must_change_password"] else "OK")
            item = self.tree.insert("", "end", values=(a["username"], a["role"], a["status"], a["failed_attempts"], state),
                                    tags=("bad" if a["locked"] or a["status"] == "Disabled" else "default",))
            self._rows[item] = a
