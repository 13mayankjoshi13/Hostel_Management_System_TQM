"""Head Warden: hostel-wide overview and staff review."""
import tkinter as tk

from app.services import dean_service
from app.services.finance_service import rupees
from app.theme import COLORS, build_panel, build_table, kpi_row, section_header


class DeanHomeScreen(tk.Frame):
    def __init__(self, parent, fonts, navigate=None):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts, self.navigate = fonts, navigate
        section_header(self, "Hostel Overview", "The whole hostel at a glance. Read-only: wardens and staff act, you review.", fonts)
        self.body = tk.Frame(self, bg=COLORS["background"])
        self.body.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        self.kpis = tk.Frame(self.body, bg=COLORS["background"])
        self.kpis.pack(fill="x")
        holder = tk.Frame(self.body, bg=COLORS["background"])
        holder.pack(fill="both", expand=True, pady=(4, 0))
        panel = build_panel(holder, "Complaints handled, last 30 days", fonts)
        self.tree = build_table(panel, ("who", "total", "resolved", "avg"), ("Assigned to", "Complaints", "Resolved", "Avg hours to resolve"),
                                (200, 100, 100, 160), height=8)
        self.tree.pack(fill="both", expand=True)

    def refresh(self):
        for child in self.kpis.winfo_children():
            child.destroy()
        o = dean_service.overview()
        go = (lambda: self.navigate("DeanEscalations")) if self.navigate else None
        rows = (
            [("Residents", f"{o['occupied']} / {o['capacity']}", "home", COLORS["accent"], COLORS["accent_soft"]),
             ("Occupancy", f"{o['occupancy']}%", "chart", COLORS["teal"], COLORS["teal_soft"]),
             ("Students out now", str(o["out_now"]), "door", COLORS["accent"], COLORS["accent_soft"]),
             ("Pending checkouts", str(o["pending_checkouts"]), "door", COLORS["teal"], COLORS["teal_soft"])],
            [("Open complaints", str(o["open_complaints"]), "chat", COLORS["accent"], COLORS["accent_soft"]),
             ("Open discipline cases", str(o["open_cases"]), "bug", COLORS["teal"], COLORS["teal_soft"]),
             ("Open incidents", str(o["open_incidents"]), "bug", COLORS["accent"], COLORS["accent_soft"]),
             ("Unpaid fees and fines", rupees(o["unpaid_paise"]), "clipboard", COLORS["teal"], COLORS["teal_soft"])],
            [("Awaiting your decision", str(o["escalations"]), "clipboard", COLORS["accent"], COLORS["accent_soft"], go)],
        )
        for items in rows:
            kpi_row(self.kpis, items, self.fonts).pack(fill="x", pady=(0, 10))
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in dean_service.staff_review():
            self.tree.insert("", "end", values=(r["who"], r["total"], r["resolved"] or 0,
                                                r["avg_hours"] if r["avg_hours"] is not None else "-"))
