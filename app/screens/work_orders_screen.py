"""Maintenance Staff: work orders with priority and parts used."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import workshop_service, stock_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)


class WorkOrdersScreen(tk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._parts = {}
        section_header(self, "Work Orders", "Repairs by priority. Closing one can take the part used out of stock.", fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "New work order", fonts)
        self.location, self.title_var, self.priority = tk.StringVar(), tk.StringVar(), tk.StringVar(value="Medium")
        form_row(card, fonts, 0, "Location", ttk.Entry(card, textvariable=self.location))
        form_row(card, fonts, 1, "Work to do", ttk.Entry(card, textvariable=self.title_var))
        form_row(card, fonts, 2, "Priority", ttk.Combobox(card, textvariable=self.priority, values=workshop_service.PRIORITIES, state="readonly"))
        ttk.Button(card, text="Create", style="Primary.TButton", command=self.on_create).grid(row=3, column=1, sticky="w", pady=(10, 0))
        cq = build_panel(left, "Student complaints waiting", fonts)
        self.queue = build_table(cq, ("id", "room", "what"), ("ID", "Room", "Complaint"), (40, 60, 230), height=5)
        self.queue.pack(fill="both", expand=True)
        style_treeview_status_tags(self.queue)
        qbar = tk.Frame(cq, bg=COLORS["surface"])
        qbar.pack(fill="x", pady=(8, 0))
        self.q_priority = tk.StringVar(value="Medium")
        ttk.Combobox(qbar, textvariable=self.q_priority, values=workshop_service.PRIORITIES, state="readonly", width=8).pack(side="left")
        ttk.Button(qbar, text="Make Work Order", style="Primary.TButton", command=self.on_from_complaint).pack(side="left", padx=6)
        panel = build_panel(right, "Work orders", fonts)
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(0, 8))
        self.open_only = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Not done only", variable=self.open_only, command=self.refresh).pack(side="left")
        self.tree = build_table(panel, ("id", "priority", "location", "title", "status", "age", "part", "source"),
                                ("ID", "Priority", "Location", "Work", "Status", "Days", "Part used", "From"), (40, 65, 70, 150, 75, 45, 95, 85), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("urgent", foreground=COLORS["danger"])
        actions = tk.Frame(panel, bg=COLORS["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.part_var, self.qty = tk.StringVar(), tk.StringVar(value="1")
        self.part_combo = ttk.Combobox(actions, textvariable=self.part_var, state="readonly", width=22)
        self.part_combo.pack(side="left")
        ttk.Entry(actions, textvariable=self.qty, width=5).pack(side="left", padx=4)
        ttk.Button(actions, text="Start", style="Secondary.TButton", command=self.on_start).pack(side="right", padx=3)
        ttk.Button(actions, text="Mark Done", style="Primary.TButton", command=self.on_done).pack(side="right", padx=3)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Work Orders", str(e))
        except Exception as e:
            handle_unexpected_error("Work Orders", "work_orders_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a work order first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_create(self):
        def go():
            workshop_service.create_order(self.location.get(), self.title_var.get(), self.priority.get())
            self.title_var.set("")
        self._run(go)

    def on_from_complaint(self):
        sel = self.queue.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select a complaint first.")
            return
        cid = self.queue.item(sel[0])["values"][0]
        self._run(lambda: workshop_service.create_from_complaint(cid, self.q_priority.get()))

    def on_start(self):
        oid = self._selected()
        if oid is not None:
            self._run(lambda: workshop_service.start(oid))

    def on_done(self):
        oid = self._selected()
        if oid is not None:
            self._run(lambda: workshop_service.complete(oid, self._parts.get(self.part_var.get()), self.qty.get()))

    def refresh(self):
        self._parts = {f"{i['name']} ({i['quantity']:g} {i['unit']})": i["item_id"] for i in stock_service.list_items("Parts")}
        self.part_combo["values"] = [""] + list(self._parts)
        keep_selection(self.tree, self._rebuild)
        for row in self.queue.get_children():
            self.queue.delete(row)
        for c in workshop_service.complaint_queue():
            self.queue.insert("", "end", values=(c["complaint_id"], c["room_number"] or "-", f"{c['category']}: {c['description']}"), tags=("default",))

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for o in workshop_service.list_orders(self.open_only.get()):
            part = f"{o['part_qty']:g} {o['part_unit']} {o['part_name']}" if o["part_name"] else "-"
            urgent = o["status"] != "Done" and o["priority"] in ("Urgent", "High")
            self.tree.insert("", "end", values=(o["order_id"], o["priority"], o["location"], o["title"], o["status"], o["age_days"], part,
                                                f"Complaint #{o['complaint_id']}" if o["complaint_id"] else "Staff"),
                             tags=("urgent" if urgent else "default",))
