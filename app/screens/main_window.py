"""
Application shell: icon sidebar, top bar (screen name, clock, account),
and the screens. Login gate: splash -> login -> home screen for the role.
"""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from datetime import datetime

from app.config import APP_NAME
from app.theme import COLORS, ScrollFrame, apply_theme, draw_icon, icon_tile, initials, _round_rect
from app.services import attendance_service, finance_service, care_service, health_service, frontdesk_service, stock_service, workshop_service, patrol_service, roomchange_service, outing_service, renewal_service, audit_findings_service, checkout_service, guest_service, inspector_service, committee_service, counselling_service, dean_service, roommate_service, lostfound_service, laundry_service, complaint_service, auth_service, settings_service, search_service, notice_service, leave_service
from app import theme
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error, report_tk_callback_exception
from app.screens.splash_screen import SplashScreen
from app.screens.login_screen import LoginScreen
from app.screens.dashboard_screen import DashboardScreen
from app.screens.calendar_screen import CalendarScreen
from app.screens.student_screen import StudentScreen
from app.screens.room_screen import RoomScreen
from app.screens.allocation_screen import AllocationScreen
from app.screens.complaint_screen import ComplaintScreen
from app.screens.leave_screen import LeaveScreen
from app.screens.bug_screen import BugScreen
from app.screens.settings_screen import SettingsScreen
from app.screens import page_stats
from app.screens.user_screen import UserScreen
from app.screens.my_room_screen import MyRoomScreen
from app.screens.my_complaints_screen import MyComplaintsScreen
from app.screens.my_leave_screen import MyLeaveScreen
from app.screens.my_details_screen import MyDetailsScreen
from app.screens.fine_screen import FineScreen
from app.screens.worker_screen import WorkerScreen
from app.screens.my_fines_screen import MyFinesScreen
from app.screens.notice_screen import NoticeScreen
from app.screens.my_notices_screen import MyNoticesScreen
from app.screens.attendance_screen import AttendanceScreen
from app.screens.visitor_screen import VisitorScreen
from app.screens.student_profile_dialog import open_student_profile
from app.screens.contacts_screen import ContactsScreen
from app.screens.student_home_screen import StudentHomeScreen
from app.screens.hostel_map_screen import HostelMapScreen
from app.screens.events_screen import EventsScreen
from app.screens.duty_screen import DutyScreen
from app.screens.reports_screen import ReportsScreen
from app.screens.fees_screen import FeesScreen
from app.screens.dues_screen import DuesScreen
from app.screens.deposits_screen import DepositsScreen
from app.screens.discipline_screen import DisciplineScreen
from app.screens.inspection_screen import InspectionScreen
from app.screens.welfare_screen import WelfareScreen
from app.screens.sick_room_screen import SickRoomScreen
from app.screens.parcels_screen import ParcelsScreen
from app.screens.renewals_screen import RenewalsScreen
from app.screens.checkouts_screen import CheckoutsScreen
from app.screens.inspector_screens import InspectionVisitsScreen, InspectorFollowupsScreen, CorrectiveActionsScreen
from app.screens.guest_screens import AlumniProfileScreen, AlumniStaysScreen, GuestStaysScreen
from app.screens.audit_screens import AuditChecksScreen, AuditFindingsScreen
from app.screens.committee_screens import MenuPollsScreen, CommitteeMeetingsScreen, MealCommentsScreen
from app.screens.counselling_screen import CounsellingScreen
from app.screens.dean_home_screen import DeanHomeScreen
from app.screens.dean_escalations_screen import DeanEscalationsScreen
from app.screens.id_verify_screen import IdVerifyScreen
from app.screens.parent_home_screen import ParentHomeScreen
from app.screens.parent_fees_screen import ParentFeesScreen
from app.screens.parent_activity_screen import ParentActivityScreen
from app.screens.parent_notices_screen import ParentNoticesScreen
from app.screens.my_outings_screen import MyOutingsScreen
from app.screens.outings_screen import OutingsScreen
from app.screens.pass_check_screen import PassCheckScreen
from app.screens.emergency_sos_screen import EmergencySOSScreen
from app.screens.parent_messages_screen import ParentMessagesScreen
from app.screens.room_changes_screen import RoomChangesScreen
from app.screens.roommate_concerns_screen import RoommateConcernsScreen
from app.screens.my_roommate_screen import MyRoommateScreen
from app.screens.lost_found_screen import LostFoundScreen
from app.screens.laundry_screen import LaundryScreen
from app.screens.my_services_screen import MyServicesScreen
from app.screens.stock_screen import StockScreen
from app.screens.work_orders_screen import WorkOrdersScreen
from app.screens.patrol_screen import PatrolScreen
from app.screens.incidents_screen import IncidentsScreen
from app.screens.desk_requests_screen import DeskRequestsScreen
from app.screens.expected_visitors_screen import ExpectedVisitorsScreen
from app.screens.my_desk_screen import MyDeskScreen
from app.screens.medicines_screen import MedicinesScreen
from app.screens.certificates_screen import CertificatesScreen
from app.screens.security_screen import SecurityScreen
from app.screens.backup_screen import BackupScreen
from app.screens.staff_log_screen import StaffLogScreen
from app.screens.mess_screen import MessScreen
from app.screens.my_mess_screen import MyMessScreen
from app.screens.gate_screen import GateScreen
from app.screens.cleaning_screen import CleaningScreen
from app.utils import session
from app.utils.idle import IdleTracker
from app.utils.logging_service import log_audit
from app.config import IDLE_TIMEOUT_MINUTES

# key, label, icon
_NAV_ITEMS = [
    ("Dashboard", "Dashboard", "grid"),
    ("StudentHome", "Home", "grid"),
    ("Duty", "My Duty", "grid"),
    ("ShiftLog", "Shift Log", "clipboard"),
    ("HostelMap", "Hostel Map", "door"),
    ("Events", "Hostel Events", "calendar"),
    ("Calendar", "Calendar", "calendar"),
    ("Students", "Students", "user"),
    ("Rooms", "Rooms", "door"),
    ("Allocation", "Room Allocation", "key"),
    ("Complaints", "Complaints", "chat"),
    ("Leaves", "Leave Tracking", "plane"),
    ("Fines", "Fines", "clipboard"),
    ("Fees", "Fees", "clipboard"),
    ("Dues", "Dues", "chat"),
    ("Deposits", "Deposits", "key"),
    ("Notices", "Notices", "chat"),
    ("Attendance", "Attendance", "clipboard"),
    ("Discipline", "Discipline", "bug"),
    ("Inspections", "Inspections", "door"),
    ("Welfare", "Welfare", "user"),
    ("SickRoom", "Sick Room", "user"),
    ("Parcels", "Parcels", "key"),
    ("Renewals", "Room Renewals", "door"),
    ("Checkouts", "Checkouts", "door"),
    ("IDCheck", "ID Verify", "user"),
    ("InspectionVisits", "Inspection Visits", "clipboard"),
    ("InspectorFollowups", "Follow-ups", "bug"),
    ("CorrectiveActions", "Corrective Actions", "clipboard"),
    ("AlumniStays", "My Stays", "home"),
    ("AlumniProfile", "Alumni Profile", "user"),
    ("GuestStays", "Guest Stays", "home"),
    ("AuditChecks", "Compliance Checks", "clipboard"),
    ("AuditFindings", "Audit Findings", "bug"),
    ("MenuPolls", "Menu Polls", "clipboard"),
    ("MealComments", "Meal Comments", "chat"),
    ("CommitteeMeetings", "Meetings", "users"),
    ("Counselling", "Counselling", "chat"),
    ("WellbeingTrends", "Wellbeing Trends", "chart"),
    ("DeanHome", "Hostel Overview", "chart"),
    ("DeanEscalations", "Escalations", "clipboard"),
    ("ParentHome", "My Child", "user"),
    ("ParentFees", "Fee Statement", "key"),
    ("ParentActivity", "Activity", "clipboard"),
    ("ParentNotices", "Notices and Events", "chat"),
    ("ParentMessages", "Messages to Warden", "chat"),
    ("WardenMessages", "Parent Messages", "chat"),
    ("MySOS", "Emergency SOS", "alert-triangle"),
    ("EmergencySOS", "SOS Queue", "alert-triangle"),
    ("GateSOS", "SOS Alerts", "alert-triangle"),
    ("MyOutings", "My Outings", "door"),
    ("Outings", "Outings", "door"),
    ("PassCheck", "Pass Check", "door"),
    ("RoomChanges", "Room Changes", "door"),
    ("LostFound", "Lost and Found", "key"),
    ("Laundry", "Laundry", "clipboard"),
    ("MyServices", "My Services", "grid"),
    ("MyRoommate", "Roommate", "user"),
    ("RoommateConcerns", "Roommate Concerns", "chat"),
    ("WorkOrders", "Work Orders", "clipboard"),
    ("Parts", "Parts", "key"),
    ("Patrol", "Patrol", "door"),
    ("Incidents", "Incidents", "bug"),
    ("Supplies", "Supplies", "key"),
    ("MessStock", "Kitchen Stock", "key"),
    ("DeskRequests", "Document Requests", "clipboard"),
    ("Expected", "Expected Visitors", "users"),
    ("MyDesk", "My Desk", "key"),
    ("Medicines", "Medicines", "clipboard"),
    ("Certificates", "Certificates", "clipboard"),
    ("Visitors", "Visitors", "users"),
    ("Gate", "Gate Log", "key"),
    ("Mess", "Mess", "clipboard"),
    ("Cleaning", "Cleaning", "clipboard"),
    ("Contacts", "Wardens & Emergency", "users"),
    ("Settings", "Settings", "gear"),
    ("Workers", "Workers", "users"),
    ("Bugs", "Bug Tracker", "bug"),
    ("Reports", "Reports", "clipboard"),
    ("Security", "Security", "key"),
    ("Backup", "Backup", "grid"),
    ("Users", "User Management", "users"),
    ("MyRoom", "My Room", "home"),
    ("MyMess", "My Mess", "home"),
    ("MyComplaints", "My Complaints", "chat"),
    ("MyLeave", "My Leave", "plane"),
    ("MyFines", "My Fines", "clipboard"),
    ("MyNotices", "My Notices", "chat"),
    ("MyDetails", "My Details", "user"),
]

_COMMON = ["Settings"]
ROLE_SCREENS = {
    "Student": ["StudentHome", "MyRoom", "MyComplaints", "MyLeave", "MyFines", "MyMess", "MyOutings", "MyDesk", "MyServices", "MyRoommate", "MyNotices", "MyDetails", "MySOS"] + _COMMON,
    "Parent": ["ParentHome", "ParentFees", "ParentActivity", "ParentNotices", "ParentMessages"] + _COMMON,
    "Staff": ["Dashboard", "Parcels", "DeskRequests", "Expected", "Notices", "Workers"] + _COMMON,
    "Mess Staff": ["Duty", "ShiftLog", "Mess", "MessStock"] + _COMMON,
    "Maintenance Staff": ["Duty", "ShiftLog", "WorkOrders", "Parts"] + _COMMON,
    "Security Staff": ["Duty", "ShiftLog", "Gate", "PassCheck", "IDCheck", "Visitors", "LostFound", "Patrol", "Incidents", "GateSOS"] + _COMMON,
    "Housekeeping Staff": ["Duty", "ShiftLog", "Cleaning", "Laundry", "Supplies"] + _COMMON,
    "Warden": ["Dashboard", "HostelMap", "Complaints", "Leaves", "Attendance", "Outings", "Checkouts", "GuestStays", "CorrectiveActions", "Discipline", "Inspections", "Welfare", "RoommateConcerns", "SickRoom", "Medicines", "Certificates", "Events", "Calendar", "EmergencySOS", "WardenMessages"] + _COMMON,
    "Administrator": ["Dashboard", "Students", "Rooms", "Allocation", "RoomChanges", "Renewals", "Reports", "Contacts"] + _COMMON,
    "Inspector": ["InspectionVisits", "InspectorFollowups"] + _COMMON,
    "Alumni": ["AlumniStays", "AlumniProfile"] + _COMMON,
    "Auditor": ["AuditChecks", "AuditFindings"] + _COMMON,
    "Mess Committee": ["MenuPolls", "MealComments", "CommitteeMeetings"] + _COMMON,
    "Counsellor": ["Counselling", "WellbeingTrends"] + _COMMON,
    "Head Warden": ["DeanHome", "DeanEscalations"] + _COMMON,
    "Accountant": ["Dashboard", "Fees", "Fines", "Dues", "Deposits"] + _COMMON,
    "Super Admin": ["Dashboard", "Users", "Security", "Backup", "Bugs"] + _COMMON,
}
# Every screen above belongs to exactly one role. Only these are shared on purpose:
# Settings (own appearance and password), Dashboard (home page whose content is built per role),
# Duty and ShiftLog (the four specialists' home pages, each showing only that role's own work).
SHARED_SCREENS = ("Settings", "Dashboard", "Duty", "ShiftLog")


def _allowed_screens(role: str) -> list:
    wanted = ROLE_SCREENS.get(role, [])
    return [key for key, _, _ in _NAV_ITEMS if key in wanted]


def _home_screen(role: str) -> str:
    if role in session.SPECIALIST_ROLES:
        return "Duty"
    return {"Student": "StudentHome", "Parent": "ParentHome", "Head Warden": "DeanHome", "Counsellor": "Counselling", "Mess Committee": "MenuPolls", "Auditor": "AuditChecks", "Alumni": "AlumniStays", "Inspector": "InspectionVisits"}.get(role, "Dashboard")


class NavItem(tk.Canvas):
    """Sidebar entry: rounded highlight when active, icon + label."""

    def __init__(self, parent, key, label, icon, fonts, on_click):
        super().__init__(parent, height=42, bg=COLORS["sidebar_bg"], highlightthickness=0, bd=0, cursor="hand2")
        self.key, self.label, self.icon, self.fonts = key, label, icon, fonts
        self.active = False
        self.hover = False
        self.badge = 0
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", lambda e: on_click(key))
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))

    def _set_hover(self, value):
        self.hover = value
        self._draw()

    def set_badge(self, count):
        if count != self.badge:
            self.badge = count
            self._draw()

    def set_active(self, value):
        self.active = value
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 60)
        bg = COLORS["accent_soft"] if self.active else COLORS["background"] if self.hover else COLORS["sidebar_bg"]
        if bg != COLORS["sidebar_bg"]:
            _round_rect(self, 0, 2, w - 1, 40, 12, fill=bg, outline="")
        color = COLORS["accent"] if self.active else COLORS["text_tertiary"]
        icon = tk.Canvas(self, width=20, height=20, bg=bg, highlightthickness=0, bd=0)
        draw_icon(icon, self.icon, 20, color)
        icon.bind("<Button-1>", lambda e: self.event_generate("<Button-1>"))
        self.create_window(16, 11, anchor="nw", window=icon)
        self.create_text(48, 21, anchor="w", text=self.label,
                         fill=COLORS["accent"] if self.active else COLORS["text_secondary"],
                         font=self.fonts["nav_active"] if self.active else self.fonts["nav"])
        if self.badge:
            self.create_oval(w - 44, 11, w - 20, 31, fill=COLORS["danger"], outline="")
            self.create_text(w - 32, 21, text=str(self.badge) if self.badge < 100 else "99+", fill="#FFFFFF",
                             font=self.fonts["small_bold"])


class MainWindow(tk.Tk):
    def __init__(self, show_splash: bool = True):
        super().__init__()
        self.report_callback_exception = report_tk_callback_exception
        self.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.title(APP_NAME)
        height = min(800, max(self.winfo_screenheight() - 80, 640))
        self.geometry(f"1280x{height}")
        self.minsize(1100, 640)

        self._current = None
        self._user = None
        self._body = None
        theme.set_appearance(*settings_service.get_appearance())
        self._build_ui()
        self._idle = IdleTracker(IDLE_TIMEOUT_MINUTES * 60)
        for sequence in ("<Motion>", "<Key>", "<Button>", "<MouseWheel>"):
            self.bind_all(sequence, lambda e: self._idle.touch(), add="+")
        self._tick()

        if show_splash:
            self.withdraw()
            SplashScreen(self, self.fonts, on_finish=self._show_login)
        else:
            self._show_login()

    def _build_ui(self):
        self.fonts = apply_theme(self)
        self.screens = {}
        self._nav_items = {}
        self._body = tk.Frame(self, bg=COLORS["background"])
        self._body.pack(fill="both", expand=True)

        self._build_sidebar(self._body)

        main = tk.Frame(self._body, bg=COLORS["background"])
        main.pack(side="left", fill="both", expand=True)
        self._build_topbar(main)
        self.content = tk.Frame(main, bg=COLORS["background"])
        self.content.pack(fill="both", expand=True)

        self._create_screens()

    def _enter_user_ui(self, user: dict):
        self._update_account_info(user)
        self.search_box.pack_forget()
        if "Students" in _allowed_screens(user["role"]) or user["role"] in session.WARDEN_ROLES:
            self.search_box.pack(side="left", padx=(24, 0))
        allowed = _allowed_screens(user["role"])
        for item in self._nav_items.values():
            item.pack_forget()
        for key, _, _ in _NAV_ITEMS:
            if key in allowed and key != "Settings":
                self._nav_items[key].pack(fill="x", padx=14, pady=1)
        if "Settings" in allowed:
            if "Settings" in self.screens:
                self.screens["Settings"].destroy()
            self.screens["Settings"] = SettingsScreen(self.content, self.fonts, self._change_appearance)
            self.screens["Settings"].place(relx=0, rely=0, relwidth=1, relheight=1)

    def _change_appearance(self):
        """Rebuild the whole window in the saved theme, then come back to Settings."""
        theme.set_appearance(*settings_service.get_appearance(session.get_user()))
        self._body.destroy()
        self._build_ui()
        self._enter_user_ui(self._user)
        self.show_screen("Settings")

    def _show_login(self):
        self._idle.touch()
        LoginScreen(self, self.fonts, on_success=self._enter_app)

    def _force_password_change(self) -> bool:
        prompt = "The default password must be replaced before you continue.\nNew password:"
        while True:
            new_password = simpledialog.askstring("Set a new password", prompt, parent=self, show="•")
            if new_password is None:
                return False
            try:
                auth_service.complete_forced_password_change(new_password)
                messagebox.showinfo("Password changed", "Your password has been updated.", parent=self)
                return True
            except ValidationError as e:
                prompt = f"{e}\nNew password:"

    def _enter_app(self, user: dict):
        if user.get("must_change_password") and not self._force_password_change():
            self._handle_logout()
            return
        self._idle.touch()
        self._user = user
        if settings_service.get_appearance(user["username"]) != theme.current_appearance():
            theme.set_appearance(*settings_service.get_appearance(user["username"]))
            self._body.destroy()
            self._build_ui()
        self._enter_user_ui(user)
        self.deiconify()
        self.show_screen(_home_screen(user["role"]))

    def _change_own_password(self):
        current = simpledialog.askstring("Change password", "Current password:", parent=self, show="•")
        if current is None:
            return
        new = simpledialog.askstring("Change password", "New password:", parent=self, show="•")
        if new is None:
            return
        again = simpledialog.askstring("Change password", "Type the new password again:", parent=self, show="•")
        if again is None:
            return
        try:
            if new != again:
                raise ValidationError("The two new passwords do not match.")
            auth_service.change_own_password(current, new)
            messagebox.showinfo("Password changed", "Your password has been updated.", parent=self)
        except ValidationError as e:
            messagebox.showerror("Invalid Input", str(e), parent=self)
        except Exception as e:
            handle_unexpected_error("User", "change_own_password_ui", e)

    def _handle_logout(self):
        auth_service.logout()
        self.withdraw()
        self._show_login()

    # ------------------------------------------------------------ chrome
    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=COLORS["sidebar_bg"], width=232)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Frame(parent, bg=COLORS["border"], width=1).pack(side="left", fill="y")

        brand = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], cursor="hand2")
        brand.pack(fill="x", padx=18, pady=(20, 18))
        brand_icon = icon_tile(brand, "home", COLORS["accent"], size=40, bg=COLORS["sidebar_bg"])
        brand_icon.pack(side="left")
        brand_icon.configure(cursor="hand2")
        text = tk.Frame(brand, bg=COLORS["sidebar_bg"], cursor="hand2")
        text.pack(side="left", padx=(10, 0))
        lbl_brand = tk.Label(text, text="Hostel MS", bg=COLORS["sidebar_bg"], fg=COLORS["text_primary"],
                  font=self.fonts["brand"], cursor="hand2")
        lbl_brand.pack(anchor="w")
        lbl_sub = tk.Label(text, text="Management System", bg=COLORS["sidebar_bg"], fg=COLORS["text_tertiary"],
                  font=self.fonts["small"], cursor="hand2")
        lbl_sub.pack(anchor="w")

        def _go_home(e=None):
            if self._user:
                self.show_screen(_home_screen(self._user["role"]))

        for w in (brand, brand_icon, text, lbl_brand, lbl_sub):
            w.bind("<Button-1>", _go_home)

        nav_scroll = ScrollFrame(sidebar, bg=COLORS["sidebar_bg"])
        nav_scroll.pack(fill="both", expand=True)
        self.nav_wrap = nav_scroll.inner
        for key, label, icon in _NAV_ITEMS:
            self._nav_items[key] = NavItem(self.nav_wrap, key, label, icon, self.fonts, self.show_screen)

        footer = tk.Frame(sidebar, bg=COLORS["sidebar_bg"])
        footer.pack(fill="x", padx=18, pady=(0, 16))
        tk.Frame(footer, bg=COLORS["border"], height=1).pack(fill="x", pady=(0, 10))
        settings_link = tk.Label(footer, text="Settings", bg=COLORS["sidebar_bg"], fg=COLORS["text_secondary"],
                                  font=self.fonts["body"], cursor="hand2")
        settings_link.pack(anchor="w", pady=(0, 8))
        settings_link.bind("<Button-1>", lambda e: self.show_screen("Settings"))
        change_pw = tk.Label(footer, text="Change password", bg=COLORS["sidebar_bg"], fg=COLORS["text_secondary"],
                              font=self.fonts["body"], cursor="hand2")
        change_pw.pack(anchor="w", pady=(0, 8))
        change_pw.bind("<Button-1>", lambda e: self._change_own_password())
        logout = tk.Label(footer, text="Log out", bg=COLORS["sidebar_bg"], fg=COLORS["accent"],
                           font=self.fonts["body_bold"], cursor="hand2")
        logout.pack(anchor="w")
        logout.bind("<Button-1>", lambda e: self._handle_logout())
        tk.Label(footer, text="TQM Q09 — Reduce Bugs", bg=COLORS["sidebar_bg"], fg=COLORS["text_tertiary"],
                  font=self.fonts["small"]).pack(anchor="w", pady=(6, 0))

    def _build_topbar(self, parent):
        bar = tk.Frame(parent, bg=COLORS["background"], height=64)
        bar.pack(fill="x", padx=28)
        bar.pack_propagate(False)

        self.crumb = tk.Label(bar, text="", bg=COLORS["background"], fg=COLORS["text_tertiary"],
                               font=self.fonts["label"])
        self.crumb.pack(side="left")

        self._build_search(bar)

        account = tk.Frame(bar, bg=COLORS["background"], cursor="hand2")
        account.pack(side="right")
        self.avatar = tk.Canvas(account, width=38, height=38, bg=COLORS["background"], highlightthickness=0, cursor="hand2")
        self.avatar.pack(side="right", padx=(10, 0))
        names = tk.Frame(account, bg=COLORS["background"], cursor="hand2")
        names.pack(side="right")
        self.account_name = tk.Label(names, text="", bg=COLORS["background"], fg=COLORS["text_primary"],
                                      font=self.fonts["body_bold"], cursor="hand2")
        self.account_name.pack(anchor="e")
        self.account_role = tk.Label(names, text="", bg=COLORS["background"], fg=COLORS["text_tertiary"],
                                      font=self.fonts["small"], cursor="hand2")
        self.account_role.pack(anchor="e")

        def _go_profile(e=None):
            if not self._user:
                return
            if self._user.get("role") == "Student":
                self.show_screen("MyDetails")
            else:
                self.show_screen("Settings")

        for w in (account, self.avatar, names, self.account_name, self.account_role):
            w.bind("<Button-1>", _go_profile)

        tk.Frame(account, bg=COLORS["border_strong"], width=1, height=28).pack(side="right", padx=16)
        clock = tk.Frame(account, bg=COLORS["background"])
        clock.pack(side="right")
        self.clock_time = tk.Label(clock, text="", bg=COLORS["background"], fg=COLORS["text_primary"],
                                    font=self.fonts["body_bold"])
        self.clock_time.pack(anchor="e")
        self.clock_date = tk.Label(clock, text="", bg=COLORS["background"], fg=COLORS["text_tertiary"],
                                    font=self.fonts["small"])
        self.clock_date.pack(anchor="e")


    def _build_search(self, bar):
        self.search_var = tk.StringVar()
        self._search_hits = []
        self.search_box = tk.Frame(bar, bg=COLORS["background"])
        self.search_box.pack(side="left", padx=(24, 0))
        tk.Label(self.search_box, text="Search", bg=COLORS["background"], fg=COLORS["text_tertiary"],
                 font=self.fonts["small"]).pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(self.search_box, textvariable=self.search_var, width=28)
        self.search_entry.pack(side="left")
        self.search_list = tk.Listbox(self, height=8, activestyle="none", bd=0, highlightthickness=1,
                                      highlightbackground=COLORS["border_strong"], bg=COLORS["surface"],
                                      fg=COLORS["text_primary"], selectbackground=COLORS["accent_soft"],
                                      selectforeground=COLORS["text_primary"], font=self.fonts["body"])
        self.search_entry.bind("<KeyRelease>", self._run_search)
        self.search_entry.bind("<Escape>", lambda e: self._hide_search())
        self.search_entry.bind("<FocusOut>", lambda e: self.after(200, self._hide_search))
        self.search_entry.bind("<Down>", lambda e: (self.search_list.focus_set(), self.search_list.selection_set(0)))
        self.search_list.bind("<ButtonRelease-1>", self._pick_search)
        self.search_list.bind("<Return>", self._pick_search)

    def _hide_search(self):
        self.search_list.place_forget()

    def _run_search(self, event=None):
        if event is not None and event.keysym in ("Escape", "Down", "Return"):
            return
        user = getattr(self, "_user", None)
        if not user or not ("Students" in _allowed_screens(user["role"]) or user["role"] in session.WARDEN_ROLES):
            return
        try:
            self._search_hits = search_service.search(self.search_var.get())
        except Exception:
            self._search_hits = []
        self._search_hits = [h for h in self._search_hits if h["screen"] in _allowed_screens(user["role"]) or h.get("student_id")]
        if not self._search_hits:
            self._hide_search()
            return
        self.search_list.delete(0, "end")
        for h in self._search_hits:
            self.search_list.insert("end", f"{h['kind']}: {h['title']}  —  {h['detail']}")
        self.update_idletasks()
        x = self.search_entry.winfo_rootx() - self.winfo_rootx()
        y = self.search_entry.winfo_rooty() - self.winfo_rooty() + self.search_entry.winfo_height() + 2
        self.search_list.place(x=x, y=y, width=460)
        self.search_list.lift()

    def _pick_search(self, event=None):
        sel = self.search_list.curselection()
        if not sel:
            return
        hit = self._search_hits[sel[0]]
        self._hide_search()
        self.search_var.set("")
        if hit.get("student_id"):
            open_student_profile(self, hit["student_id"])
        else:
            self.show_screen(hit["screen"])

    def refresh_badges(self):
        user = getattr(self, "_user", None)
        if not user or not self._nav_items:
            return
        counts = {}
        try:
            if user["role"] == "Student":
                counts["MyNotices"] = notice_service.unread_count()
            if user["role"] in session.ROLE_CATEGORIES:
                counts["Duty"] = complaint_service.queue_open_count()
            if user["role"] == "Warden":
                counts["Leaves"] = leave_service.pending_count()
                counts["Welfare"] = care_service.summary()["followups_due"]
                health = health_service.summary()
                counts["SickRoom"] = health["resting"]
                counts["Medicines"] = health["low_stock"]
            if user["role"] == "Warden":
                counts["Outings"] = outing_service.warden_summary()["pending"]
                counts["Checkouts"] = checkout_service.open_count()
                counts["GuestStays"] = guest_service.pending_count()
                counts["CorrectiveActions"] = inspector_service.warden_open_count()
                counts["RoommateConcerns"] = roommate_service.open_count()
                counts["Attendance"] = attendance_service.night_summary()["unmarked"]
            if user["role"] == "Inspector":
                counts["InspectorFollowups"] = inspector_service.awaiting_verification_count()
            if user["role"] == "Auditor":
                counts["AuditFindings"] = audit_findings_service.open_count()
            if user["role"] == "Mess Committee":
                counts["MenuPolls"] = committee_service.open_poll_count()
                counts["CommitteeMeetings"] = committee_service.upcoming_count()
            if user["role"] == "Counsellor":
                counts["Counselling"] = counselling_service.open_count()
            if user["role"] == "Head Warden":
                counts["DeanEscalations"] = dean_service.open_count()
            if user["role"] == "Security Staff":
                counts["PassCheck"] = outing_service.security_summary()["out_now"]
            if user["role"] == "Administrator":
                counts["RoomChanges"] = roomchange_service.pending_count()
                counts["Renewals"] = renewal_service.counts()["waiting"]
            if user["role"] == "Security Staff":
                counts["LostFound"] = lostfound_service.open_count()
            if user["role"] == "Housekeeping Staff":
                counts["Laundry"] = laundry_service.ready_count()
            if user["role"] == "Maintenance Staff":
                counts["WorkOrders"] = workshop_service.summary()["open"]
                counts["Parts"] = stock_service.low_count("Parts")
            if user["role"] == "Security Staff":
                counts["Incidents"] = patrol_service.summary()["open_incidents"]
                counts["Patrol"] = patrol_service.summary()["checkpoints_left"]
            if user["role"] == "Housekeeping Staff":
                counts["Supplies"] = stock_service.low_count("Supplies")
            if user["role"] == "Mess Staff":
                counts["MessStock"] = stock_service.low_count("Mess")
            if user["role"] == "Staff":
                desk = frontdesk_service.summary()
                counts["Parcels"] = desk["parcels_waiting"]
                counts["DeskRequests"] = desk["requests_pending"]
                counts["Expected"] = desk["visitors_today"]
            if user["role"] == "Accountant":
                counts["Dues"] = finance_service.summary()["overdue_students"]
        except Exception:
            counts = {}
        for key, item in self._nav_items.items():
            item.set_badge(counts.get(key, 0))

    def exit_app(self):
        """Closing the window ends the session cleanly, so the audit log shows the log-out."""
        auth_service.logout()
        self.destroy()

    def destroy(self):
        job = getattr(self, "_tick_job", None)
        if job:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        super().destroy()

    def _check_idle(self):
        if session.is_logged_in() and self._idle.expired():
            log_audit("Auth", "IdleLogout", session.get_user(), "Success",
                       f"'{session.get_user()}' was logged out after {IDLE_TIMEOUT_MINUTES} minutes of inactivity.")
            self._handle_logout()
            messagebox.showinfo("Logged out", f"You were logged out after {IDLE_TIMEOUT_MINUTES} minutes of "
                                              "inactivity. Please log in again.", parent=self)

    def _tick(self):
        self._check_idle()
        now = datetime.now()
        self.clock_time.configure(text=now.strftime("%I:%M:%S %p"))
        self.clock_date.configure(text=now.strftime("%a, %d %b %Y"))
        self._ticks = getattr(self, "_ticks", 0) + 1
        if self._ticks % 30 == 0:
            self.refresh_badges()
        if self._ticks % 30 == 0 and getattr(self, "_current", None) in ("Dashboard", "StudentHome", "Duty"):
            try:
                self.screens[self._current].refresh()
            except Exception:
                pass
        self._tick_job = self.after(1000, self._tick)

    def _update_account_info(self, user: dict):
        self.account_name.configure(text=user["username"].replace("_", " ").title())
        self.account_role.configure(text=user["role"])
        self.avatar.delete("all")
        self.avatar.create_oval(0, 0, 37, 37, fill=COLORS["accent"], outline="")
        self.avatar.create_text(19, 19, text=initials(user["username"]), fill="#FFFFFF",
                                font=self.fonts["body_bold"])

    # ------------------------------------------------------------ screens
    def _create_screens(self):
        self.screens["Dashboard"] = DashboardScreen(self.content, self.fonts, navigate=self.show_screen)
        self.screens["Calendar"] = CalendarScreen(self.content, self.fonts)
        self.screens["Students"] = StudentScreen(self.content, self.fonts)
        self.screens["Rooms"] = RoomScreen(self.content, self.fonts)
        self.screens["Allocation"] = AllocationScreen(self.content, self.fonts)
        self.screens["Complaints"] = ComplaintScreen(self.content, self.fonts)
        self.screens["Leaves"] = LeaveScreen(self.content, self.fonts)
        self.screens["Bugs"] = BugScreen(self.content, self.fonts)
        self.screens["Users"] = UserScreen(self.content, self.fonts)
        self.screens["Reports"] = ReportsScreen(self.content, self.fonts)
        self.screens["Discipline"] = DisciplineScreen(self.content, self.fonts)
        self.screens["Inspections"] = InspectionScreen(self.content, self.fonts)
        self.screens["Welfare"] = WelfareScreen(self.content, self.fonts)
        self.screens["SickRoom"] = SickRoomScreen(self.content, self.fonts)
        self.screens["Parcels"] = ParcelsScreen(self.content, self.fonts)
        self.screens["Renewals"] = RenewalsScreen(self.content, self.fonts)
        self.screens["Checkouts"] = CheckoutsScreen(self.content, self.fonts)
        self.screens["IDCheck"] = IdVerifyScreen(self.content, self.fonts)
        self.screens["InspectionVisits"] = InspectionVisitsScreen(self.content, self.fonts)
        self.screens["InspectorFollowups"] = InspectorFollowupsScreen(self.content, self.fonts)
        self.screens["CorrectiveActions"] = CorrectiveActionsScreen(self.content, self.fonts)
        self.screens["AlumniStays"] = AlumniStaysScreen(self.content, self.fonts)
        self.screens["AlumniProfile"] = AlumniProfileScreen(self.content, self.fonts)
        self.screens["GuestStays"] = GuestStaysScreen(self.content, self.fonts)
        self.screens["AuditChecks"] = AuditChecksScreen(self.content, self.fonts)
        self.screens["AuditFindings"] = AuditFindingsScreen(self.content, self.fonts)
        self.screens["MenuPolls"] = MenuPollsScreen(self.content, self.fonts)
        self.screens["MealComments"] = MealCommentsScreen(self.content, self.fonts)
        self.screens["CommitteeMeetings"] = CommitteeMeetingsScreen(self.content, self.fonts)
        self.screens["Counselling"] = CounsellingScreen(self.content, self.fonts, "sessions")
        self.screens["WellbeingTrends"] = CounsellingScreen(self.content, self.fonts, "trends")
        self.screens["DeanHome"] = DeanHomeScreen(self.content, self.fonts, navigate=self.show_screen)
        self.screens["DeanEscalations"] = DeanEscalationsScreen(self.content, self.fonts)
        self.screens["ParentHome"] = ParentHomeScreen(self.content, self.fonts)
        self.screens["ParentFees"] = ParentFeesScreen(self.content, self.fonts)
        self.screens["ParentActivity"] = ParentActivityScreen(self.content, self.fonts)
        self.screens["ParentNotices"] = ParentNoticesScreen(self.content, self.fonts)
        self.screens["ParentMessages"] = ParentMessagesScreen(self.content, self.fonts, "parent")
        self.screens["WardenMessages"] = ParentMessagesScreen(self.content, self.fonts, "warden")
        self.screens["MySOS"] = EmergencySOSScreen(self.content, self.fonts, "student")
        self.screens["EmergencySOS"] = EmergencySOSScreen(self.content, self.fonts, "warden")
        self.screens["GateSOS"] = EmergencySOSScreen(self.content, self.fonts, "security")
        self.screens["MyOutings"] = MyOutingsScreen(self.content, self.fonts)
        self.screens["Outings"] = OutingsScreen(self.content, self.fonts)
        self.screens["PassCheck"] = PassCheckScreen(self.content, self.fonts)
        self.screens["RoomChanges"] = RoomChangesScreen(self.content, self.fonts)
        self.screens["RoommateConcerns"] = RoommateConcernsScreen(self.content, self.fonts)
        self.screens["MyRoommate"] = MyRoommateScreen(self.content, self.fonts)
        self.screens["LostFound"] = LostFoundScreen(self.content, self.fonts)
        self.screens["Laundry"] = LaundryScreen(self.content, self.fonts)
        self.screens["MyServices"] = MyServicesScreen(self.content, self.fonts)
        self.screens["WorkOrders"] = WorkOrdersScreen(self.content, self.fonts)
        self.screens["Parts"] = StockScreen(self.content, self.fonts, "Parts")
        self.screens["Patrol"] = PatrolScreen(self.content, self.fonts)
        self.screens["Incidents"] = IncidentsScreen(self.content, self.fonts)
        self.screens["Supplies"] = StockScreen(self.content, self.fonts, "Supplies")
        self.screens["MessStock"] = StockScreen(self.content, self.fonts, "Mess")
        self.screens["DeskRequests"] = DeskRequestsScreen(self.content, self.fonts)
        self.screens["Expected"] = ExpectedVisitorsScreen(self.content, self.fonts)
        self.screens["MyDesk"] = MyDeskScreen(self.content, self.fonts)
        self.screens["Medicines"] = MedicinesScreen(self.content, self.fonts)
        self.screens["Certificates"] = CertificatesScreen(self.content, self.fonts)
        self.screens["Security"] = SecurityScreen(self.content, self.fonts)
        self.screens["Backup"] = BackupScreen(self.content, self.fonts)
        self.screens["MyRoom"] = MyRoomScreen(self.content, self.fonts)
        self.screens["MyComplaints"] = MyComplaintsScreen(self.content, self.fonts)
        self.screens["MyLeave"] = MyLeaveScreen(self.content, self.fonts)
        self.screens["MyFines"] = MyFinesScreen(self.content, self.fonts)
        self.screens["Fines"] = FineScreen(self.content, self.fonts)
        self.screens["Fees"] = FeesScreen(self.content, self.fonts)
        self.screens["Dues"] = DuesScreen(self.content, self.fonts)
        self.screens["Deposits"] = DepositsScreen(self.content, self.fonts)
        self.screens["Workers"] = WorkerScreen(self.content, self.fonts)
        self.screens["StudentHome"] = StudentHomeScreen(self.content, self.fonts, navigate=self.show_screen)
        self.screens["HostelMap"] = HostelMapScreen(self.content, self.fonts)
        self.screens["Events"] = EventsScreen(self.content, self.fonts)
        self.screens["Notices"] = NoticeScreen(self.content, self.fonts)
        self.screens["MyNotices"] = MyNoticesScreen(self.content, self.fonts)
        self.screens["Attendance"] = AttendanceScreen(self.content, self.fonts)
        self.screens["Visitors"] = VisitorScreen(self.content, self.fonts)
        self.screens["Duty"] = DutyScreen(self.content, self.fonts, navigate=self.show_screen)
        self.screens["ShiftLog"] = StaffLogScreen(self.content, self.fonts)
        self.screens["Mess"] = MessScreen(self.content, self.fonts)
        self.screens["MyMess"] = MyMessScreen(self.content, self.fonts)
        self.screens["Gate"] = GateScreen(self.content, self.fonts)
        self.screens["Cleaning"] = CleaningScreen(self.content, self.fonts)
        self.screens["Contacts"] = ContactsScreen(self.content, self.fonts)
        self.screens["MyDetails"] = MyDetailsScreen(self.content, self.fonts)
        for key, screen in self.screens.items():
            page_stats.attach(screen, key, self.fonts)
            screen.place(relx=0, rely=0, relwidth=1, relheight=1)

    def show_screen(self, key: str):
        if key not in _allowed_screens(session.get_role()):
            return
        self._current = key
        self._hide_search()
        self.screens[key].tkraise()
        self.screens[key].refresh()
        labels = {k: label for k, label, _ in _NAV_ITEMS}
        self.crumb.configure(text=f"Hostel MS  /  {labels[key]}")
        self.refresh_badges()
        for nav_key, item in self._nav_items.items():
            item.set_active(nav_key == key)
