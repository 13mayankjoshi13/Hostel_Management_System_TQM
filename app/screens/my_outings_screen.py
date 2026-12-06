"""Student: ask for an outing and print the pass once the guardian's permission is recorded."""
import tkinter as tk
import webbrowser
from datetime import datetime, timedelta
from tkinter import ttk, messagebox

from app.services import outing_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags, status_tag)


class MyOutingsScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        section_header(self, "My Outings", "Ask for an outing. The Warden confirms with your guardian, then you can print the pass.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Request an outing", fonts)
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        self.dest, self.purpose = tk.StringVar(), tk.StringVar()
        self.start, self.back = tk.StringVar(value=f"{tomorrow} 17:00"), tk.StringVar(value=f"{tomorrow} 20:00")
        form_row(card, fonts, 0, "Destination", ttk.Entry(card, textvariable=self.dest))
        form_row(card, fonts, 1, "Purpose", ttk.Entry(card, textvariable=self.purpose))
        form_row(card, fonts, 2, "Leave (YYYY-MM-DD HH:MM)", ttk.Entry(card, textvariable=self.start))
        form_row(card, fonts, 3, "Return by", ttk.Entry(card, textvariable=self.back))
        ttk.Button(card, text="Send Request", style="Primary.TButton", command=self.on_request).grid(row=4, column=1, sticky="w", pady=(10, 0))
        tk.Label(left, text=f"Leave between {outing_service.OUT_FROM} and {outing_service.OUT_UNTIL}, back the same day by {outing_service.LATEST_RETURN}.",
                 bg=COLORS["background"], fg=COLORS["text_secondary"], font=fonts["label"], wraplength=360, justify="left").pack(anchor="w", pady=(10, 0))
        panel = build_panel(right, "My outings", fonts)
        self.tree = build_table(panel, ("id", "dest", "leave", "back", "status", "pass", "code", "note"),
                                ("ID", "Destination", "Leave", "Return by", "Status", "Pass no.", "Code", "Note"),
                                (40, 100, 110, 110, 80, 110, 60, 140), height=10)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("late", foreground=COLORS["danger"])
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        ttk.Button(bar, text="Print Pass", style="Primary.TButton", command=self.on_print).pack(side="left")
        ttk.Button(bar, text="Cancel Selected", style="Secondary.TButton", command=self.on_cancel).pack(side="left", padx=6)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an outing first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("My Outings", str(e))
        except Exception as e:
            handle_unexpected_error("My Outings", "my_outings_ui", e)

    def on_request(self):
        def go():
            outing_service.request_outing(self.dest.get(), self.purpose.get(), self.start.get(), self.back.get())
            self.dest.set("")
            self.purpose.set("")
        self._run(go)

    def on_cancel(self):
        oid = self._selected()
        if oid is not None:
            self._run(lambda: outing_service.cancel(oid))

    def on_print(self):
        oid = self._selected()
        if oid is None:
            return
        try:
            webbrowser.open("file:///" + outing_service.print_pass(oid).replace("\\", "/"))
        except ValidationError as e:
            messagebox.showerror("Pass", str(e))
        except Exception as e:
            handle_unexpected_error("My Outings", "print_pass_ui", e)

    def refresh(self):
        keep_selection(self.tree, self._rebuild)

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for o in outing_service.my_outings():
            status = "Expired" if o["expired"] else o["status"] + (" (late)" if o["late"] else "")
            show = o["status"] in ("Approved", "Out", "Returned")
            self.tree.insert("", "end", values=(o["outing_id"], o["destination"], o["out_at"], o["return_by"], status,
                                                o["pass_number"] if show else "-", o["pass_code"] if show else "-", o["permission_note"] or "-"),
                             tags=("late" if o["late"] else status_tag(o["status"]),))
