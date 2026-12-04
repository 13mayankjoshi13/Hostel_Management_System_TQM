"""Super Admin backup and restore."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import backup_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, kpi_row, section_header, style_treeview_status_tags


class BackupScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Backup", "Save a copy of all hostel data, check it is healthy, or restore an earlier copy.", fonts)
        self.kpis = tk.Frame(self, bg=COLORS["background"])
        self.kpis.pack(fill="x", padx=28, pady=(0, 12))
        wrapper = tk.Frame(self, bg=COLORS["background"])
        wrapper.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        panel = build_panel(wrapper, "Saved backups", fonts)
        self.tree = build_table(panel, ("name", "created", "size"), ("File", "Created", "Size (KB)"), (260, 160, 90), height=8)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(anchor="e", pady=(10, 0))
        ttk.Button(bar, text="Check database", style="Secondary.TButton", command=self.on_verify).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Restore selected", style="Secondary.TButton", command=self.on_restore).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Back up now", style="Primary.TButton", command=self.on_backup).pack(side="left")

    def _run(self, fn):
        try:
            fn()
        except ValidationError as e:
            messagebox.showerror("Backup", str(e))
        except Exception as e:
            handle_unexpected_error("Backup", "backup_ui", e)

    def on_backup(self):
        def go():
            name = backup_service.create_backup()
            self.refresh()
            messagebox.showinfo("Backup", f"Saved {name}.")
        self._run(go)

    def on_verify(self):
        self._run(lambda: messagebox.showinfo("Database check", "The database is healthy."
                                              if backup_service.verify() else "The database has problems. Restore a backup."))

    def on_restore(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a backup first.")
            return
        name = self.tree.item(sel[0])["values"][0]
        if not messagebox.askyesno("Restore", f"Replace all current data with {name}?\nA safety copy of today's data is saved first."):
            return

        def go():
            safety = backup_service.restore_backup(name)
            self.refresh()
            messagebox.showinfo("Restore", f"Restored. Previous data kept as {safety}. Restart the app to see everything fresh.")
        self._run(go)

    def refresh(self):
        backups = backup_service.list_backups()
        for w in self.kpis.winfo_children():
            w.destroy()
        newest = backups[0]["created"] if backups else "Never"
        items = [("Backups", str(len(backups)), "clipboard", COLORS["info"], COLORS["info_soft"]),
                 ("Last backup", newest, "calendar", COLORS["success"], COLORS["success_soft"]),
                 ("Database size", f"{backup_service.database_size_kb()} KB", "grid", COLORS["accent"], COLORS["accent_soft"]),
                 ("Tables", str(len(backup_service.table_counts())), "door", COLORS["orange"], COLORS["orange_soft"])]
        kpi_row(self.kpis, items, self.fonts).pack(fill="x")
        for row in self.tree.get_children():
            self.tree.delete(row)
        for b in backups:
            self.tree.insert("", "end", values=(b["name"], b["created"], b["size_kb"]), tags=("default",))
