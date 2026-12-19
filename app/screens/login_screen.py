"""
Login screen (Batch 9). A modal Toplevel shown after the splash and
before the main window's content — the app stays withdrawn until
authenticate() succeeds.
"""
import tkinter as tk
from tkinter import ttk

from app.screens.signup_screen import SignupDialog
from app.theme import COLORS, icon_tile
from app.config import APP_NAME
from app.services import auth_service
from app.utils.validation import ValidationError

_PANEL_TEXT = {
    "Student": ("Student login", "Sign in to see your room, fines, leave and complaints."),
    "Parent": ("Parent login", "Parents: see your child's fees, leave, outings, notices and attendance."),
    "Staff": ("Staff login", "Wardens and staff: sign in to manage your part of the hostel."),
    "Head Warden": ("Head Warden login", "Oversight of the whole hostel: overview, escalations from the Warden and decisions."),
    "Counsellor": ("Counsellor login", "Private counselling sessions, referrals and anonymous wellbeing trends."),
    "Mess Committee": ("Mess Committee login", "Student representatives: menu polls, meal comments and committee meetings."),
    "Auditor": ("Auditor login", "Internal compliance: read-only checks on fees, stock and records, and the findings register."),
    "Alumni": ("Alumni login", "Former residents and visiting guests: your profile and guest-room stays."),
    "Inspector": ("Inspector login", "Fire, Health and University inspectors: record visits and verify follow-ups."),
    "Admin": ("Admin login", "Administrators: students, rooms, accounts and reports."),
    "Super Admin": ("Super Admin login", "Full control: settings, quality tools, audit and all accounts."),
}

_QUICK_LOGINS = (
    ("Student", "student", "student123", "Student"),
    ("Parent", "parent", "parent123", "Parent"),
    ("Warden", "warden", "warden123", "Staff"),
    ("Staff", "hostel_staff", "staff123", "Staff"),
    ("Security", "security_staff", "security123", "Staff"),
    ("Mess", "mess_staff", "mess123", "Staff"),
    ("Maintenance", "maintenance_staff", "maint123", "Staff"),
    ("Housekeeping", "housekeeping_staff", "house123", "Staff"),
    ("Accountant", "accountant", "account123", "Staff"),
    ("Head Warden", "head_warden", "headwarden123", "Head Warden"),
    ("Counsellor", "counsellor", "counsel123", "Counsellor"),
    ("Mess Committee", "mess_committee", "committee123", "Mess Committee"),
    ("Auditor", "auditor", "audit123", "Auditor"),
    ("Alumni", "alumni", "alumni123", "Alumni"),
    ("Inspector", "inspector", "inspect123", "Inspector"),
    ("Admin", "hostel_admin", "admin123", "Admin"),
    ("Super Admin", "superadmin", "admin123", "Super Admin"),
)

CORE_PANELS = ("Student", "Parent", "Staff", "Admin", "Super Admin")
INTERNAL_PANELS = ("Head Warden", "Counsellor", "Mess Committee", "Auditor")
EXTERNAL_PANELS = ("Alumni", "Inspector")
_DEMO = {}
for _label, _user, _pwd, _panel in _QUICK_LOGINS:
    _DEMO.setdefault(_panel, []).append((_label, _user, _pwd))


class LoginScreen(tk.Toplevel):
    def __init__(self, master, fonts, on_success):
        super().__init__(master)
        self.fonts = fonts
        self._on_success = on_success

        self.title(f"{APP_NAME} — Log In")
        self.configure(bg=COLORS["surface"])
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close_request)

        width, height = 860, 700
        self.update_idletasks()
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        hero = tk.Canvas(self, width=300, height=height, bg=COLORS["hero"], highlightthickness=0)
        hero.pack(side="left", fill="y")
        for cx, cy, r, col in ((250, 60, 90, COLORS["hero_alt"]), (60, 400, 70, COLORS["hero_alt"]),
                                (230, 370, 36, COLORS["hero_alt2"]), (40, 120, 20, COLORS["hero_alt2"])):
            hero.create_oval(cx - r, cy - r, cx + r, cy + r, fill=col, outline="")
        hero.create_window(36, 60, anchor="nw",
                           window=icon_tile(hero, "home", COLORS["accent"], size=52, bg=COLORS["hero"], radius=14))
        hero.create_text(36, 150, anchor="nw", text="Hostel\nManagement\nSystem", fill="#FFFFFF",
                         font=fonts["hero"])
        hero.create_text(36, 250, anchor="nw", text="Rooms, complaints and leaves\nin one place.",
                         fill=COLORS["hero_text"], font=fonts["body"])

        wrapper = tk.Frame(self, bg=COLORS["surface"])
        wrapper.pack(side="left", fill="both", expand=True, padx=40, pady=32)

        self.panel = "Student"
        self._tab_labels = {}
        for group, names in (("", CORE_PANELS), ("Internal", INTERNAL_PANELS), ("External", EXTERNAL_PANELS)):
            row = tk.Frame(wrapper, bg=COLORS["surface"])
            row.pack(fill="x", pady=(0, 4))
            if group:
                tk.Label(row, text=group, bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=fonts["label"], width=8,
                         anchor="w").pack(side="left")
            for name in names:
                tab = tk.Label(row, text=name, font=fonts["label"], cursor="hand2", padx=9, pady=5)
                tab.pack(side="left", padx=(0, 6))
                tab.bind("<Button-1>", lambda e, n=name: self.select_panel(n))
                self._tab_labels[name] = tab
        tk.Frame(wrapper, bg=COLORS["surface"], height=8).pack()

        self.title_label = tk.Label(wrapper, text="", bg=COLORS["surface"], fg=COLORS["text_primary"],
                                     font=fonts["header"])
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(wrapper, text="", bg=COLORS["surface"], fg=COLORS["text_secondary"],
                                         font=fonts["subheader"], wraplength=380, justify="left")
        self.subtitle_label.pack(anchor="w", pady=(2, 10))

        self.demo_box = tk.Frame(wrapper, bg=COLORS["accent_soft"], padx=10, pady=10,
                                 highlightthickness=1, highlightbackground=COLORS["accent"])
        self.demo_buttons = []
        self.demo_hint = tk.Label(self.demo_box, bg=COLORS["accent_soft"], fg=COLORS["text_secondary"], font=fonts["label"])

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.username_label = tk.Label(wrapper, text="Username", bg=COLORS["surface"], fg=COLORS["text_secondary"],
                                       font=fonts["label"])
        self.username_label.pack(anchor="w")
        username_entry = ttk.Entry(wrapper, textvariable=self.username_var)
        username_entry.pack(fill="x", pady=(2, 10))

        tk.Label(wrapper, text="Password", bg=COLORS["surface"], fg=COLORS["text_secondary"],
                  font=fonts["label"]).pack(anchor="w")
        password_entry = ttk.Entry(wrapper, textvariable=self.password_var, show="•")
        password_entry.pack(fill="x", pady=(2, 6))

        self.error_label = tk.Label(wrapper, text="", bg=COLORS["surface"], fg=COLORS["danger"],
                                      font=fonts["label"], wraplength=380, justify="left")
        self.error_label.pack(anchor="w", pady=(0, 6))

        ttk.Button(wrapper, text="Log In", style="Primary.TButton",
                    command=self.on_login).pack(fill="x", pady=(4, 0))

        self.signup_label = tk.Label(wrapper, text="New student? Create an account", bg=COLORS["surface"],
                                      fg=COLORS["accent"], font=fonts["label"], cursor="hand2")
        self.signup_label.bind("<Button-1>", lambda e: SignupDialog(self, self.fonts))

        self.hint_label = tk.Label(wrapper, text="Default accounts: superadmin / admin123 or admin / admin123",
                                    bg=COLORS["surface"], fg=COLORS["text_tertiary"], font=fonts["label"])

        username_entry.bind("<Return>", lambda e: password_entry.focus_set())
        password_entry.bind("<Return>", lambda e: self.on_login())
        self.select_panel("Student")
        self.grab_set()
        username_entry.focus_set()

    def quick_login(self, username, password, panel):
        self.panel = panel
        self.username_var.set(username)
        self.password_var.set(password)
        self.on_login()

    def select_panel(self, name: str):
        self.panel = name
        title, subtitle = _PANEL_TEXT[name]
        self.title_label.configure(text=title)
        self.subtitle_label.configure(text=subtitle)

        for tab_name, tab in self._tab_labels.items():
            active = tab_name == name
            tab.configure(bg=COLORS["accent"] if active else COLORS["background"],
                          fg="#FFFFFF" if active else COLORS["text_secondary"])
        self._show_demo(name)
        self.signup_label.pack_forget()
        self.hint_label.pack_forget()
        if name == "Student":
            self.signup_label.pack(anchor="w", pady=(10, 0))
        elif name == "Super Admin":
            self.hint_label.pack(anchor="w", pady=(10, 0))
        self.error_label.configure(text="")
        self.password_var.set("")

    def _show_demo(self, name):
        for child in self.demo_box.winfo_children():
            child.pack_forget()
            child.grid_forget()
        for button in self.demo_buttons:
            button.destroy()
        self.demo_buttons = []
        accounts = _DEMO.get(name, [])
        self.demo_box.pack_forget()
        if not accounts:
            return
        if len(accounts) == 1:
            label, user, pwd = accounts[0]
            button = ttk.Button(self.demo_box, text=f"One-click demo login: {label}", style="Primary.TButton",
                                command=lambda: self.quick_login(user, pwd, name))
            button.pack(fill="x")
            self.demo_buttons.append(button)
            self.demo_hint.configure(text=f"Demo account  {user} / {pwd}")
        else:
            for i, (label, user, pwd) in enumerate(accounts):
                button = ttk.Button(self.demo_box, text=label, command=lambda u=user, w=pwd: self.quick_login(u, w, name))
                button.grid(row=i // 4, column=i % 4, sticky="ew", padx=2, pady=2)
                self.demo_buttons.append(button)
            for col in range(4):
                self.demo_box.columnconfigure(col, weight=1)
            self.demo_hint.configure(text="One-click demo login: pick a role to sign in with its demo account.")
        self.demo_hint.grid(row=10, column=0, columnspan=4, sticky="w", pady=(6, 0)) if len(accounts) > 1 else self.demo_hint.pack(anchor="w", pady=(6, 0))
        self.demo_box.pack(fill="x", pady=(0, 12), before=self.username_label)

    def on_close_request(self):
        """Closing the log-in window with the X button quits the application (it cannot run without a login)."""
        self.grab_release()
        self.master.destroy()

    def on_login(self):
        try:
            user = auth_service.authenticate(self.username_var.get(), self.password_var.get(), self.panel)
            self.grab_release()
            self.destroy()
            self._on_success(user)
        except ValidationError as e:
            self.error_label.configure(text=str(e))
            self.password_var.set("")
