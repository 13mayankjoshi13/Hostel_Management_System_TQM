"""Stock register used by Maintenance (parts), Housekeeping (supplies) and Mess (kitchen stock)."""
import tkinter as tk
from tkinter import ttk, messagebox

from app.services import stock_service
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import (COLORS, build_panel, build_table, form_card, form_row, keep_selection, section_header,
                       split_layout, style_treeview_status_tags)

_TEXT = {"Parts": ("Parts", "Spare parts for repairs. Work orders take parts out of this register."),
         "Supplies": ("Supplies", "Cleaning supplies: record what arrives and what is used."),
         "Mess": ("Kitchen Stock", "Groceries and gas. Purchases with a cost add up to the month's spending.")}


class StockScreen(tk.Frame):
    def __init__(self, parent, fonts, area):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts, self.area = fonts, area
        title, blurb = _TEXT[area]
        section_header(self, title, blurb, fonts)
        left, right = split_layout(self, 400)
        card = form_card(left, "Add an item", fonts)
        self.name, self.unit, self.qty, self.reorder = tk.StringVar(), tk.StringVar(value="pcs"), tk.StringVar(value="0"), tk.StringVar(value="0")
        for i, (label, var) in enumerate((("Name", self.name), ("Unit", self.unit), ("Opening quantity", self.qty), ("Reorder at", self.reorder))):
            form_row(card, fonts, i, label, ttk.Entry(card, textvariable=var))
        ttk.Button(card, text="Add Item", style="Primary.TButton", command=self.on_add).grid(row=4, column=1, sticky="w", pady=(10, 0))
        self.spend = tk.Label(left, text="", bg=COLORS["background"], fg=COLORS["text_secondary"], font=fonts["label"])
        self.spend.pack(anchor="w", pady=(10, 0))

        panel = build_panel(right, "Stock", fonts)
        self.tree = build_table(panel, ("id", "name", "qty", "reorder", "flag"), ("ID", "Item", "In stock", "Reorder at", "Flag"),
                                (40, 170, 110, 90, 90), height=7)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.tree.tag_configure("low", foreground=COLORS["danger"])
        bar = tk.Frame(panel, bg=COLORS["surface"])
        bar.pack(fill="x", pady=(10, 0))
        self.amount, self.cost, self.note = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(bar, text="Qty").pack(side="left")
        ttk.Entry(bar, textvariable=self.amount, width=7).pack(side="left", padx=4)
        ttk.Label(bar, text="Cost Rs").pack(side="left")
        ttk.Entry(bar, textvariable=self.cost, width=8).pack(side="left", padx=4)
        ttk.Entry(bar, textvariable=self.note, width=14).pack(side="left", padx=4)
        ttk.Button(bar, text="Received", style="Primary.TButton", command=self.on_receive).pack(side="left", padx=3)
        ttk.Button(bar, text="Used", style="Secondary.TButton", command=self.on_use).pack(side="left")
        self.moves = build_table(panel, ("when", "item", "kind", "qty", "cost", "note"), ("When", "Item", "Move", "Qty", "Cost", "Note"),
                                 (120, 120, 50, 60, 70, 110), height=5)
        self.moves.pack(fill="both", expand=True, pady=(10, 0))
        style_treeview_status_tags(self.moves)

    def _run(self, fn):
        try:
            fn()
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Stock", str(e))
        except Exception as e:
            handle_unexpected_error("Stock", "stock_ui", e)

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("No Selection", "Select an item first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def on_add(self):
        def go():
            stock_service.add_item(self.area, self.name.get(), self.unit.get(), self.qty.get(), self.reorder.get())
            self.name.set("")
            self.qty.set("0")
        self._run(go)

    def _move(self, fn, *extra):
        item = self._selected()
        if item is None:
            return
        def go():
            fn(self.area, item, self.amount.get(), *extra)
            self.amount.set("")
            self.cost.set("")
            self.note.set("")
        self._run(go)

    def on_receive(self):
        self._move(stock_service.receive, self.cost.get(), self.note.get())

    def on_use(self):
        self._move(stock_service.use, self.note.get())

    def refresh(self):
        keep_selection(self.tree, self._rebuild)
        for row in self.moves.get_children():
            self.moves.delete(row)
        for m in stock_service.recent_moves(self.area):
            cost = f"Rs {m['cost_paise'] / 100:,.0f}" if m["cost_paise"] else "-"
            self.moves.insert("", "end", values=(m["moved_at"], m["name"], m["kind"], f"{m['quantity']:g}", cost, m["note"] or "-"), tags=("default",))
        self.spend.configure(text=f"Spent on purchases this month: Rs {stock_service.month_spend_paise(self.area) / 100:,.0f}")

    def _rebuild(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i in stock_service.list_items(self.area):
            self.tree.insert("", "end", values=(i["item_id"], i["name"], f"{i['quantity']:g} {i['unit']}", f"{i['reorder_level']:g}",
                                                "Low" if i["low"] else "-"), tags=("low" if i["low"] else "default",))
