"""Administrator reports centre."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from app.services import report_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, section_header, style_treeview_status_tags, ScrollableTreeview


class ReportsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "Reports", "Occupancy, dues and complaint performance. Export any report to CSV.", fonts)
        wrapper = tk.Frame(self, bg=COLORS["background"])
        wrapper.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        self.panel = build_panel(wrapper, "Report", fonts)
        bar = tk.Frame(self.panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.name_var = tk.StringVar(value=report_service.REPORTS[0])
        box = ttk.Combobox(bar, textvariable=self.name_var, values=report_service.REPORTS, state="readonly", width=24)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(bar, text="Export CSV", style="Primary.TButton", command=self.export).pack(side="right")
        self.summary = tk.Label(bar, text="", bg=COLORS["surface"], fg=COLORS["text_secondary"], font=fonts["label"])
        self.summary.pack(side="right", padx=12)
        self.tree = None

    def export(self):
        name = self.name_var.get()
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                                            initialfile=name.lower().replace(" ", "_") + ".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            n = report_service.export_csv(name, path)
            messagebox.showinfo("Reports", f"Exported {n} rows.")
        except (ValidationError, OSError) as e:
            messagebox.showerror("Reports", str(e))
        except Exception as e:
            handle_unexpected_error("Reports", "export_ui", e)

    def refresh(self):
        try:
            cols, rows = report_service.build(self.name_var.get())
        except ValidationError as e:
            messagebox.showerror("Reports", str(e))
            return
        if self.tree is not None:
            self.tree.destroy()
        keys = tuple(f"c{i}" for i in range(len(cols)))
        self.tree = ScrollableTreeview(self.panel, columns=keys, show="headings", height=12, style="App.Treeview")
        for k, c in zip(keys, cols):
            self.tree.heading(k, text=c, anchor="w")
            self.tree.column(k, width=110, minwidth=50, anchor="w", stretch=True)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        for r in rows:
            self.tree.insert("", "end", values=r, tags=("default",))
        self.summary.config(text=f"{len(rows)} rows")
