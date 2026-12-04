"""
Dashboard: greeting banner, KPI cards, rooms overview and recent
activity on the right; calendar and quick actions on the left.
"""
import csv
import os
import tkinter as tk
from datetime import date, datetime

from app.config import AUDIT_LOG_CSV
from app.screens.calendar_widget import CalendarWidget, UpcomingList
from app.services import (home_service, student_service, room_service, allocation_service, complaint_service,
                           bug_service, leave_service, care_service, health_service, frontdesk_service, finance_service, security_service, backup_service, report_service, worker_service)
from app.theme import (COLORS, Card, ScrollFrame, _round_rect, build_table, chip, icon_tile,
                        kpi_row, style_treeview_status_tags, make_clickable, show_detail_dialog)
from app.utils import session


def _greeting() -> str:
    hour = datetime.now().hour
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"


# What each role's home page shows. Tabs: rooms and notices are custom views, the rest are small tables.
TABS = {
    "Super Admin": [("activity", "Recent activity"), ("security", "Security events")],
    "Administrator": [("rooms", "Rooms"), ("occupancy", "Occupancy by floor")],
    "Accountant": [("overdue", "Overdue dues"), ("payments", "Recent payments")],
    "Warden": [("complaints", "Open complaints"), ("leaves", "Pending leaves"), ("resting", "In sick room now"), ("stock", "Stock to watch")],
    "Staff": [("parcels", "Parcels waiting"), ("requests", "Open requests"), ("notices", "Notices"), ("workers", "Workers today")],
}
TABLES = {
    "occupancy": (("Hostel", "Floor", "Beds", "Occupied", "Vacant", "Occupancy %"), (110, 60, 70, 80, 70, 100)),
    "overdue": (("Student", "Reg. No", "Total due", "Days overdue", "Follow-ups"), (160, 100, 110, 100, 90)),
    "payments": (("Paid on", "Student", "For", "Amount", "Method", "Receipt"), (130, 140, 110, 100, 90, 130)),
    "complaints": (("ID", "Student", "Category", "Status", "Assigned to"), (45, 150, 100, 90, 130)),
    "leaves": (("Student", "Room", "From", "To", "Reason"), (150, 70, 90, 90, 200)),
    "workers": (("Name", "Trade", "Today", "Open jobs"), (160, 110, 110, 90)),
    "resting": (("Student", "Complaint", "Diagnosis", "Seen"), (170, 150, 150, 130)),
    "stock": (("Medicine", "In stock", "Expiry", "Flag"), (180, 100, 110, 120)),
    "parcels": (("Student", "Sender", "Description", "Received", "Days waiting"), (150, 120, 180, 130, 90)),
    "requests": (("Student", "Document", "Purpose", "Status", "From"), (150, 190, 170, 80, 70)),
    "security": (("Time", "Action", "User", "Details"), (140, 110, 90, 300)),
}


class DashboardScreen(tk.Frame):
    def __init__(self, parent, fonts, navigate=None):
        super().__init__(parent, bg=COLORS["background"])
        self.fonts = fonts
        self._navigate = navigate or (lambda key: None)
        self._tab = "rooms"

        self.columnconfigure(0, weight=0, minsize=320)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.left_scroll = ScrollFrame(self, bg=COLORS["background"])
        self.left_scroll.grid(row=0, column=0, sticky="nsew", padx=(24, 10), pady=(8, 20))
        right = tk.Frame(self, bg=COLORS["background"])
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 24), pady=(8, 20))

        self._build_left(self.left_scroll.inner)
        self._build_right(right)
        self.refresh()

    # ------------------------------------------------------------ left
    def _build_left(self, left):
        self.cal_card = Card(left, fit=True)
        self.calendar = CalendarWidget(self.cal_card.body, self.fonts, on_select=lambda d: self._navigate("Calendar"))
        self.calendar.pack(fill="x")

        actions = Card(left, fit=True)
        actions.pack(fill="x", pady=(0, 0))
        tk.Label(actions.body, text="QUICK ACTIONS", bg=COLORS["surface"], fg=COLORS["text_tertiary"],
                  font=self.fonts["small_bold"]).pack(anchor="w", pady=(0, 8))
        self.actions_slot = tk.Frame(actions.body, bg=COLORS["surface"])
        self.actions_slot.pack(fill="x")

        self.upcoming_card = upcoming = Card(left, fit=True)
        tk.Label(upcoming.body, text="UPCOMING EVENTS", bg=COLORS["surface"], fg=COLORS["text_tertiary"],
                  font=self.fonts["small_bold"]).pack(anchor="w", pady=(0, 6))
        self.upcoming = UpcomingList(upcoming.body, self.fonts, limit=6,
                                     on_event_click=lambda ev: self._navigate("Events"))
        self.upcoming.pack(fill="x")
        self._actions_card = actions

    # ------------------------------------------------------------ right
    def _build_right(self, right):
        self.banner = tk.Canvas(right, height=118, bg=COLORS["background"], highlightthickness=0, bd=0)
        self.banner.pack(fill="x")
        self.banner.bind("<Configure>", lambda e: self._draw_banner())
        self._banner_text = ("", "")

        self.kpi_slot = tk.Frame(right, bg=COLORS["background"])
        self.kpi_slot.pack(fill="x", pady=(14, 14))

        panel = Card(right, fit=False)
        panel.pack(fill="both", expand=True)
        head = tk.Frame(panel.body, bg=COLORS["surface"])
        head.pack(fill="x", pady=(0, 10))
        self.head = head
        self.tab_labels = {}
        self.legend = tk.Frame(head, bg=COLORS["surface"])
        self.legend.pack(side="right")
        for text, fg, bg in (("Vacant", COLORS["success"], COLORS["success_soft"]),
                              ("Partly full", COLORS["warning"], COLORS["warning_soft"]),
                              ("Full", COLORS["accent"], COLORS["accent_soft"])):
            chip(self.legend, text, fg, bg).pack(side="left", padx=3)

        self.body = tk.Frame(panel.body, bg=COLORS["surface"])
        self.body.pack(fill="both", expand=True)

        self.rooms_scroll = ScrollFrame(self.body)
        self.activity_wrap = tk.Frame(self.body, bg=COLORS["surface"])
        self.notices_scroll = ScrollFrame(self.body)
        self.table_wrap = tk.Frame(self.body, bg=COLORS["surface"])
        self.table = None
        self.tree = build_table(self.activity_wrap, ("timestamp", "module", "action", "description"),
                                  ("Time", "Module", "Action", "Description"),
                                  (140, 100, 90, 360), height=9)
        self.tree.pack(fill="both", expand=True)
        style_treeview_status_tags(self.tree)
        self.empty_label = tk.Label(self.activity_wrap, text="No activity recorded yet.",
                                      bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=self.fonts["body"])
        self._role_built = None
        self._tab = None

    def _apply_role(self):
        """Build the tab strip and left column for the signed-in role (once per role)."""
        role = session.get_role()
        if self._role_built == role:
            return
        self._role_built = role
        for lbl in self.tab_labels.values():
            lbl.destroy()
        self.tab_labels = {}
        for key, text in TABS.get(role, []):
            lbl = tk.Label(self.head, text=text, bg=COLORS["surface"], font=self.fonts["section_title"],
                           padx=12, pady=5, cursor="hand2")
            lbl.pack(side="left", padx=(0, 6))
            lbl.bind("<Button-1>", lambda e, k=key: self._set_tab(k))
            self.tab_labels[key] = lbl
        self.cal_card.pack_forget()
        self.upcoming_card.pack_forget()
        self._actions_card.pack_forget()
        if role == "Warden":
            self.cal_card.pack(fill="x")
        self._actions_card.pack(fill="x", pady=(14, 0) if role == "Warden" else (0, 0))
        if role == "Warden":
            self.upcoming_card.pack(fill="x", pady=(14, 0))
        self._set_tab(TABS[role][0][0] if role in TABS else "rooms")

    def _fill_table(self, key):
        if self.table is not None:
            self.table.destroy()
        cols, widths = TABLES[key]
        ids = tuple(f"c{i}" for i in range(len(cols)))
        self.table = build_table(self.table_wrap, ids, cols, widths, height=9)
        self.table.pack(fill="both", expand=True)
        style_treeview_status_tags(self.table)
        for row in self._table_rows(key):
            self.table.insert("", "end", values=row, tags=("default",))

    @staticmethod
    def _table_rows(key):
        if key == "occupancy":
            return [(r["hostel"], r["floor"], r["beds"], r["occupied"], r["vacant"], f"{r['percent']}%") for r in report_service.occupancy()]
        if key == "overdue":
            return [(d["student_name"], d["reg_no"], finance_service.rupees(d["total_due"]), d["days_overdue"], d["followups"])
                    for d in finance_service.dues()]
        if key == "payments":
            return [(p["paid_at"], p["student_name"], p["what"], p["amount"], p["method"] or "-", p["receipt_number"] or "-")
                    for p in finance_service.recent_payments()]
        if key == "complaints":
            return [(c["complaint_id"], c["student_name"], c["category"], c["status"], c["assigned_to"] or "-")
                    for c in complaint_service.get_all_complaints() if c["status"] in ("Open", "Assigned")]
        if key == "leaves":
            return [(l["student_name"], l["room_number"], l["from_date"], l["to_date"], l["reason"])
                    for l in leave_service.get_all_leaves() if l["status"] == "Pending"]
        if key == "workers":
            return [(w["name"], w["trade"], w["today"], w["open_jobs"]) for w in worker_service.get_workers(active_only=True)]
        if key == "resting":
            return [(v["student_name"], v["complaint"], v["diagnosis"], v["visited_at"])
                    for v in health_service.list_visits(resting_only=True)]
        if key == "stock":
            return [(m["name"], f"{m['quantity']} {m['unit']}", m["expiry_date"], m["note"])
                    for m in health_service.list_medicines() if m["note"]]
        if key == "parcels":
            return [(p["student_name"], p["sender"], p["description"], p["received_at"], p["days_waiting"])
                    for p in frontdesk_service.list_parcels(waiting_only=True)]
        if key == "requests":
            return [(r["student_name"], r["kind"], r["purpose"], r["status"], r["source"]) for r in frontdesk_service.list_requests(open_only=True)]
        if key == "security":
            return [(e.get("timestamp", ""), e.get("action", ""), e.get("user", ""), e.get("details", ""))
                    for e in security_service.recent_events(40)]
        return []

    def _set_tab(self, key):
        self._tab = key
        for k, lbl in self.tab_labels.items():
            active = k == key
            lbl.configure(bg=COLORS["accent_soft"] if active else COLORS["surface"],
                          fg=COLORS["accent"] if active else COLORS["text_secondary"])
        self.rooms_scroll.pack_forget()
        self.activity_wrap.pack_forget()
        self.notices_scroll.pack_forget()
        self.table_wrap.pack_forget()
        if key in TABLES:
            self.table_wrap.pack(fill="both", expand=True)
            self.legend.pack_forget()
            self._fill_table(key)
        elif key == "notices":
            self.notices_scroll.pack(fill="both", expand=True)
            self.legend.pack_forget()
        elif key == "rooms":
            self.rooms_scroll.pack(fill="both", expand=True)
            self.legend.pack(side="right")
        else:
            self.activity_wrap.pack(fill="both", expand=True)
            self.legend.pack_forget()

    def _draw_banner(self):
        c = self.banner
        w = max(c.winfo_width(), 200)
        h = 118
        c.delete("all")
        _round_rect(c, 1, 1, w - 2, h - 2, 18, fill=COLORS["hero"], outline="")
        for cx, cy, r, col in ((w - 95, 59, 44, COLORS["hero_alt"]), (w - 175, 78, 26, COLORS["hero_alt2"]),
                                (w - 45, 28, 18, COLORS["hero_alt2"])):
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=col, outline="")
        title, sub = self._banner_text
        c.create_text(26, 40, anchor="w", text=title, fill="#FFFFFF", font=self.fonts["hero"])
        c.create_text(26, 72, anchor="w", text=sub, fill=COLORS["hero_text"], font=self.fonts["body"])
        c.create_text(26, 96, anchor="w", text=date.today().strftime("%A, %d %B %Y"),
                      fill=COLORS["hero_text2"], font=self.fonts["label"])

    # ------------------------------------------------------------ data
    def _can_open(self, key: str) -> bool:
        from app.screens.main_window import _allowed_screens
        return key in _allowed_screens(session.get_role())

    def _go(self, key: str):
        return (lambda: self._navigate(key)) if self._can_open(key) else None

    def _refresh_actions(self):
        for w in self.actions_slot.winfo_children():
            w.destroy()
        catalog = [("Add student", "user", COLORS["accent"], "Students"),
                   ("Allocate room", "key", COLORS["teal"], "Allocation"),
                   ("Issue fine", "clipboard", COLORS["orange"], "Fines"),
                   ("Record fee", "clipboard", COLORS["success"], "Fees"),
                   ("Dues", "chat", COLORS["pink"], "Dues"),
                   ("Deposits", "key", COLORS["accent"], "Deposits"),
                   ("Reports", "clipboard", COLORS["info"], "Reports"),
                   ("Complaints", "chat", COLORS["pink"], "Complaints"),
                   ("Record leave", "plane", COLORS["orange"], "Leaves"),
                   ("Attendance", "clipboard", COLORS["success"], "Attendance"),
                   ("Discipline", "bug", COLORS["pink"], "Discipline"),
                   ("Inspections", "door", COLORS["teal"], "Inspections"),
                   ("Welfare", "user", COLORS["info"], "Welfare"),
                   ("Sick room", "user", COLORS["pink"], "SickRoom"),
                   ("Medicines", "clipboard", COLORS["success"], "Medicines"),
                   ("Certificates", "clipboard", COLORS["info"], "Certificates"),
                   ("Hostel map", "door", COLORS["teal"], "HostelMap"),
                   ("Parcels", "key", COLORS["pink"], "Parcels"),
                   ("Requests", "clipboard", COLORS["orange"], "DeskRequests"),
                   ("Send notice", "chat", COLORS["info"], "Notices"),
                   ("Workers", "users", COLORS["teal"], "Workers"),
                   ("Security", "key", COLORS["pink"], "Security"),
                   ("Back up", "grid", COLORS["success"], "Backup"),
                   ("Accounts", "users", COLORS["accent"], "Users"),
                   ("Bugs", "bug", COLORS["orange"], "Bugs")]
        tiles = [t for t in catalog if self._can_open(t[3])][:4]
        for i, (label, icon, color, target) in enumerate(tiles):
            self.actions_slot.columnconfigure(i, weight=1)
            cell = tk.Frame(self.actions_slot, bg=COLORS["surface"], cursor="hand2")
            cell.grid(row=0, column=i, sticky="n")
            tile = icon_tile(cell, icon, color, size=46, bg=COLORS["surface"])
            tile.pack()
            text = tk.Label(cell, text=label, bg=COLORS["surface"], fg=COLORS["text_secondary"],
                            font=self.fonts["small"], wraplength=64, justify="center")
            text.pack(pady=(5, 0))
            for w in (cell, tile, text):
                w.bind("<Button-1>", lambda e, t=target: self._navigate(t))

    @staticmethod
    def _occupied_count(allocations, room_id):
        return sum(1 for a in allocations if a["room_id"] == room_id)

    def _kpis_for(self, role):
        """(banner subtitle, rows of KPI tuples) built only from what this role owns."""
        C = COLORS
        go = self._go
        if role == "Super Admin":
            sec = security_service.summary()
            backups = backup_service.list_backups()
            bugs = bug_service.get_all_bugs()
            open_bugs = sum(1 for b in bugs if b["status"] in ("Open", "In Progress"))
            last = backups[0]["created"][:10] if backups else "Never"
            return (f"{sec['accounts']} accounts, {sec['locked']} locked, last backup {last}", [
                [("Accounts", str(sec["accounts"]), "users", C["accent"], C["accent_soft"], go("Users")),
                 ("Locked now", str(sec["locked"]), "key", C["danger"], C["pink_soft"], go("Security")),
                 ("Disabled", str(sec["disabled"]), "gear", C["orange"], C["orange_soft"], go("Security")),
                 ("Failed logins", str(sec["failed_logins"]), "bug", C["pink"], C["pink_soft"], go("Security"))],
                [("Backups", str(len(backups)), "clipboard", C["info"], C["info_soft"], go("Backup")),
                 ("Last backup", last, "calendar", C["success"], C["success_soft"], go("Backup")),
                 ("Open bugs", str(open_bugs), "bug", C["orange"], C["orange_soft"], go("Bugs"))]])
        if role == "Administrator":
            students = student_service.get_all_students()
            rooms = room_service.get_all_rooms()
            allocations = allocation_service.get_active_allocations()
            capacity = sum(r["capacity"] for r in rooms)
            occupancy = round(len(allocations) / capacity * 100) if capacity else 0
            full_rooms = sum(1 for r in rooms if self._occupied_count(allocations, r["room_id"]) >= r["capacity"])
            self._rooms = rooms
            self._occupied = {}
            for al in allocations:
                self._occupied[al["room_id"]] = self._occupied.get(al["room_id"], 0) + 1
            return (f"{len(students)} students, {len(rooms)} rooms, {occupancy}% of beds occupied", [
                [("Students", str(len(students)), "users", C["accent"], C["accent_soft"], go("Students")),
                 ("Beds occupied", f"{occupancy}%", "door", C["teal"], C["teal_soft"], go("Allocation")),
                 ("Vacant beds", str(max(0, capacity - len(allocations))), "key", C["success"], C["success_soft"], go("Allocation"))],
                [("Rooms", str(len(rooms)), "door", C["info"], C["info_soft"], go("Rooms")),
                 ("Full rooms", str(full_rooms), "key", C["orange"], C["orange_soft"], go("Allocation"))]])
        if role == "Accountant":
            f = finance_service.summary()
            r = lambda paise: f"Rs {paise / 100:,.0f}"
            return (f"{r(f['outstanding'])} outstanding from {f['overdue_students']} overdue students", [
                [("Collected today", r(f["collected_today"]), "clipboard", C["success"], C["success_soft"], go("Fees")),
                 ("Collected this month", r(f["collected_month"]), "calendar", C["info"], C["info_soft"], go("Fees")),
                 ("Outstanding", r(f["outstanding"]), "chat", C["orange"], C["orange_soft"], go("Dues"))],
                [("Overdue students", str(f["overdue_students"]), "bug", C["danger"], C["pink_soft"], go("Dues")),
                 ("Deposits held", r(f["deposits_held"]), "key", C["accent"], C["accent_soft"], go("Deposits"))]])
        if role == "Warden":
            att = home_service.staff_home()["attendance"]
            complaints = complaint_service.get_all_complaints()
            leaves = leave_service.get_all_leaves()
            pending = sum(1 for l in leaves if l["status"] == "Pending")
            on_leave = sum(1 for l in leaves if l["status"] == "On Leave")
            open_c = sum(1 for c in complaints if c["status"] in ("Open", "Assigned"))
            care = care_service.summary()
            h = health_service.summary()
            return (f"{open_c} open complaints, {pending} leave requests, {care['open_cases']} open cases", [
                [("Open complaints", str(open_c), "chat", C["orange"], C["orange_soft"], go("Complaints")),
                 ("Leave requests", str(pending), "plane", C["info"], C["info_soft"], go("Leaves")),
                 ("On leave now", str(on_leave), "plane", C["teal"], C["teal_soft"], go("Leaves")),
                 ("Open cases", str(care["open_cases"]), "bug", C["danger"], C["pink_soft"], go("Discipline"))],
                [("Present today", str(att["Present"]), "users", C["success"], C["success_soft"], go("Attendance")),
                 ("Absent today", str(att["Absent"]), "chat", C["pink"], C["pink_soft"], go("Attendance")),
                 ("Not marked today", str(att["Unmarked"]), "clipboard", C["orange"], C["orange_soft"], go("Attendance")),
                 ("Follow-ups due", str(care["followups_due"]), "user", C["info"], C["info_soft"], go("Welfare"))],
                [("In sick room", str(h["resting"]), "user", C["pink"], C["pink_soft"], go("SickRoom")),
                 ("Low stock", str(h["low_stock"]), "key", C["orange"], C["orange_soft"], go("Medicines")),
                 ("Expired / expiring", str(h["expiry_issues"]), "bug", C["danger"], C["pink_soft"], go("Medicines")),
                 ("Certificates this month", str(h["certificates_month"]), "clipboard", C["accent"], C["accent_soft"], go("Certificates"))]])
        workers = worker_service.get_workers(active_only=True)
        notices = home_service.staff_home()["notices"]
        desk = frontdesk_service.summary()
        return (f"{len(workers)} workers on the roll, {len(notices)} recent notices", [
            [("Workers", str(len(workers)), "users", C["accent"], C["accent_soft"], go("Workers")),
             ("Present today", str(sum(1 for w in workers if w["today"] == "Present")), "users", C["success"], C["success_soft"], go("Workers")),
             ("Not marked", str(sum(1 for w in workers if w["today"] == "Not marked")), "clipboard", C["orange"], C["orange_soft"], go("Workers"))],
            [("Parcels waiting", str(desk["parcels_waiting"]), "key", C["pink"], C["pink_soft"], go("Parcels")),
             ("Open requests", str(desk["requests_open"]), "clipboard", C["orange"], C["orange_soft"], go("DeskRequests")),
             ("Visitors today", str(desk["visitors_today"]), "users", C["teal"], C["teal_soft"], go("Expected")),
             ("Recent notices", str(len(notices)), "chat", C["info"], C["info_soft"], go("Notices"))]])

    def _refresh_banner_and_kpis(self):
        role = session.get_role()
        subtitle, rows = self._kpis_for(role)
        self._home = home_service.staff_home() if role == "Staff" else {"notices": []}
        name = session.get_user().replace("_", " ").title()
        self._banner_text = (f"{_greeting()}, {name}", subtitle)
        self._draw_banner()
        for w in self.kpi_slot.winfo_children():
            w.destroy()
        for i, items in enumerate(rows):
            if i:
                tk.Frame(self.kpi_slot, height=10, bg=COLORS["background"]).pack()
            kpi_row(self.kpi_slot, items, self.fonts).pack(fill="x")

    def _refresh_rooms(self):
        if not hasattr(self, "_rooms"):
            return
        inner = self.rooms_scroll.inner
        for w in inner.winfo_children():
            w.destroy()
        if not self._rooms:
            tk.Label(inner, text="No rooms yet. Add rooms in the Rooms screen.", bg=COLORS["surface"],
                      fg=COLORS["text_tertiary"], font=self.fonts["body"]).pack(pady=20)
            return
        blocks = {}
        for room in sorted(self._rooms, key=lambda r: r["room_number"]):
            blocks.setdefault(room["room_number"][:1].upper(), []).append(room)
        columns = 4
        for block, rooms in blocks.items():
            tk.Label(inner, text=f"BLOCK {block}", bg=COLORS["surface"], fg=COLORS["text_tertiary"],
                      font=self.fonts["small_bold"]).pack(anchor="w", pady=(4, 6))
            grid = tk.Frame(inner, bg=COLORS["surface"])
            grid.pack(fill="x", pady=(0, 8))
            for col in range(columns):
                grid.columnconfigure(col, weight=1, uniform="room")
            for i, room in enumerate(rooms):
                taken = self._occupied.get(room["room_id"], 0)
                if taken == 0:
                    fg, soft, label = COLORS["success"], COLORS["success_soft"], "Vacant"
                elif taken >= room["capacity"]:
                    fg, soft, label = COLORS["accent"], COLORS["accent_soft"], "Full"
                else:
                    fg, soft, label = COLORS["warning"], COLORS["warning_soft"], "Partly full"
                cell = tk.Frame(grid, bg=soft, cursor="hand2", padx=10, pady=8)
                cell.grid(row=i // columns, column=i % columns, sticky="ew", padx=4, pady=4)
                tk.Label(cell, text=room["room_number"], bg=soft, fg=COLORS["text_primary"],
                          font=self.fonts["body_bold"]).pack(anchor="w")
                tk.Label(cell, text=f"{taken}/{room['capacity']} beds · {room['room_type']}", bg=soft,
                          fg=COLORS["text_secondary"], font=self.fonts["small"]).pack(anchor="w")
                tk.Label(cell, text=label, bg=soft, fg=fg, font=self.fonts["small_bold"]).pack(anchor="w", pady=(3, 0))
                for w in [cell] + list(cell.winfo_children()):
                    w.bind("<Button-1>", lambda e: self._navigate("Allocation"))
        self.rooms_scroll.update_scroll()

    def _refresh_notices(self):
        inner = self.notices_scroll.inner
        for w in inner.winfo_children():
            w.destroy()
        notices = self._home["notices"]
        if not notices:
            tk.Label(inner, text="No notices sent yet. Announcements sent from the Notices screen will appear here.",
                     bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=self.fonts["body"]).pack(anchor="w", pady=12, padx=8)
            return
        for n in notices:
            card = Card(inner, pad=12, radius=12, fit=True)
            card.pack(fill="x", pady=5, padx=4)
            target = n["student_name"] or {"All": "Everyone", "Boys": "Boys hostel", "Girls": "Girls hostel"}.get(n["audience"], n["audience"])
            top = tk.Frame(card.body, bg=COLORS["surface"])
            top.pack(fill="x")
            tk.Label(top, text=n["title"], bg=COLORS["surface"], fg=COLORS["text_primary"],
                     font=self.fonts["body_bold"]).pack(side="left")
            chip(top, target, COLORS["accent"], COLORS["accent_soft"]).pack(side="right")
            tk.Label(card.body, text=f"By {n['created_by']} · {n['created_at']}",
                     bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=self.fonts["small"]).pack(anchor="w", pady=(2, 4))
            body_prev = n["body"][:140] + ("…" if len(n["body"]) > 140 else "")
            tk.Label(card.body, text=body_prev, bg=COLORS["surface"], fg=COLORS["text_secondary"],
                     font=self.fonts["body"], wraplength=480, justify="left").pack(anchor="w")

            def handle_notice_click(notice=n, tgt=target):
                show_detail_dialog(
                    self, notice["title"], f"Posted by {notice['created_by']} on {notice['created_at']}",
                    "chat", COLORS["accent"],
                    [("Notice Title", notice["title"]),
                     ("Audience", tgt),
                     ("Posted By", notice["created_by"]),
                     ("Date & Time", notice["created_at"]),
                     ("Full Content", notice["body"])],
                    action_btn_text="Open in Notices",
                    on_action=lambda: self._navigate("Notices")
                )

            make_clickable(card, handle_notice_click)
        self.notices_scroll.update_scroll()

    def _refresh_activity(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = self._read_recent_audit_entries(limit=9)
        if not rows:
            self.tree.pack_forget()
            self.empty_label.pack(fill="x", pady=8)
            return
        self.empty_label.pack_forget()
        self.tree.pack(fill="both", expand=True)
        for entry in rows:
            self.tree.insert("", "end", values=(
                entry.get("timestamp", ""), entry.get("module", ""),
                entry.get("action", ""), entry.get("description", ""),
            ), tags=("default",))

        def on_activity_open(e=None):
            sel = self.tree.selection()
            if not sel:
                return
            vals = self.tree.item(sel[0])["values"]
            show_detail_dialog(
                self, "Activity Audit Record", f"{vals[1]} · {vals[2]}", "clipboard", COLORS["info"],
                [("Timestamp", vals[0]),
                 ("Module", vals[1]),
                 ("Action", vals[2]),
                 ("Description", vals[3])],
                action_btn_text="View All Logs in Settings",
                on_action=lambda: self._navigate("Settings")
            )

        self.tree.bind("<Double-1>", on_activity_open)
        self.tree.bind("<Return>", on_activity_open)

    @staticmethod
    def _read_recent_audit_entries(limit=9):
        if not os.path.exists(AUDIT_LOG_CSV):
            return []
        try:
            with open(AUDIT_LOG_CSV, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            return list(reversed(rows[-limit:]))
        except Exception:
            return []

    def refresh(self):
        role = session.get_role()
        if role not in TABS:
            return
        self._apply_role()
        self._refresh_actions()
        self._refresh_banner_and_kpis()
        if role == "Administrator":
            self._refresh_rooms()
        if role == "Staff":
            self._refresh_notices()
        if role == "Super Admin":
            self._refresh_activity()
        if role == "Warden":
            self.calendar.refresh()
            self.upcoming.refresh()
        if self._tab in TABLES:
            self._fill_table(self._tab)
        if hasattr(self, "left_scroll"):
            self.left_scroll.update_scroll()
