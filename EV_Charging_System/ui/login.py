"""
ui/login.py - Login Page
EV Charging Station Allotment System

Modern glassmorphism-style login with:
  - Email / Password fields
  - Show/hide password toggle
  - Login + Register + Forgot Password buttons
  - Animated EV illustration panel
  - Demo credentials hint
"""

import customtkinter as ctk
import tkinter as tk
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import auth


class LoginPage(ctk.CTkFrame):
    """Login screen frame – embedded inside the main app window."""

    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate = navigate_callback
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left decorative panel
        self._build_left_panel()
        # Right form panel
        self._build_right_panel()

    # ------------------------------------------------------------------
    def _build_left_panel(self) -> None:
        left = ctk.CTkFrame(self, fg_color=CLR["sidebar"], corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=1)

        inner = ctk.CTkFrame(left, fg_color="transparent")
        inner.grid(row=0, column=0, padx=40, pady=40)

        # EV illustration (canvas drawing)
        canvas = tk.Canvas(inner, width=320, height=260,
                           bg=CLR["sidebar"], highlightthickness=0)
        canvas.pack(pady=(0, 20))
        self._draw_ev_illustration(canvas)

        ctk.CTkLabel(
            inner,
            text="⚡ EV Charging Station",
            font=("Segoe UI", 22, "bold"),
            text_color=CLR["primary"],
        ).pack()

        ctk.CTkLabel(
            inner,
            text="Smart Slot Allocation System",
            font=FONT["body"],
            text_color=CLR["text_muted"],
        ).pack(pady=(4, 20))

        # Feature bullets
        features = [
            ("🔋", "Priority-based Smart Allocation"),
            ("📍", "Nearest Station Finder"),
            ("⏱️", "Real-time Charging Tracker"),
            ("💳", "Seamless Payment Gateway"),
        ]
        for icon, text in features:
            row = ctk.CTkFrame(inner, fg_color="#1E293B", corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=icon, font=FONT["icon"],
                         text_color=CLR["accent"]).pack(side="left", padx=(12, 8), pady=8)
            ctk.CTkLabel(row, text=text, font=FONT["small"],
                         text_color=CLR["text_white"]).pack(side="left")

    def _draw_ev_illustration(self, c) -> None:
        """Draw a stylised charging EV on canvas."""
        # Road
        c.create_rectangle(0, 220, 320, 260, fill="#1E293B", outline="")
        c.create_rectangle(10, 238, 310, 244, fill="#374151", outline="", dash=(12, 8))

        # Station pole
        c.create_rectangle(250, 100, 265, 220, fill="#374151", outline="")
        c.create_rectangle(244, 100, 271, 130, fill=CLR["primary"], outline="")
        c.create_text(257, 115, text="⚡", fill="white", font=("Segoe UI Emoji", 10))

        # Cable
        c.create_line(244, 125, 200, 155, fill=CLR["accent"], width=3, smooth=True)

        # Car
        c.create_rectangle(60, 155, 215, 220, fill=CLR["primary"], outline="")
        c.create_polygon(80, 155, 105, 115, 185, 115, 200, 155,
                         fill=CLR["primary_dark"], outline="")
        c.create_polygon(108, 152, 118, 120, 148, 120, 152, 152,
                         fill="#0EA5E9", outline="")
        c.create_polygon(158, 152, 160, 120, 183, 120, 192, 152,
                         fill="#0EA5E9", outline="")
        c.create_oval(72, 208, 110, 240, fill="#111827", outline=CLR["primary"], width=2)
        c.create_oval(155, 208, 193, 240, fill="#111827", outline=CLR["primary"], width=2)
        c.create_oval(82, 216, 100, 232, fill="#1F2937", outline="")
        c.create_oval(165, 216, 183, 232, fill="#1F2937", outline="")

        # Charging indicator
        c.create_text(137, 185, text="⚡", fill=CLR["accent"],
                      font=("Segoe UI Emoji", 16))

        # Stars / glow
        for (x, y, s) in [(30, 40, "★"), (290, 70, "✦"), (15, 150, "·"),
                          (300, 170, "✦"), (40, 200, "·")]:
            c.create_text(x, y, text=s, fill=CLR["accent"],
                          font=("Segoe UI", 12, "bold"))

    # ------------------------------------------------------------------
    def _build_right_panel(self) -> None:
        right = ctk.CTkFrame(self, fg_color=CLR["bg"], corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(right, fg_color=CLR["bg_card"],
                            corner_radius=20,
                            border_width=1,
                            border_color=CLR["border"])
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=36, pady=36, fill="both", expand=True)

        # Header
        ctk.CTkLabel(inner, text="⚡", font=("Segoe UI Emoji", 36),
                     text_color=CLR["primary"]).pack()
        ctk.CTkLabel(inner, text="Welcome Back",
                     font=FONT["h2"], text_color=CLR["text"]).pack(pady=(4, 2))
        ctk.CTkLabel(inner, text="Sign in to your account",
                     font=FONT["small"], text_color=CLR["text_muted"]).pack(pady=(0, 20))

        # Email
        ctk.CTkLabel(inner, text="Email Address", font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        self.email_var = ctk.StringVar()
        self.email_entry = ctk.CTkEntry(
            inner, textvariable=self.email_var,
            placeholder_text="you@example.com",
            height=42, corner_radius=10,
            border_color=CLR["border"],
            font=FONT["body"],
        )
        self.email_entry.pack(fill="x", pady=(4, 12))

        # Password
        ctk.CTkLabel(inner, text="Password", font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        pwd_frame = ctk.CTkFrame(inner, fg_color="transparent")
        pwd_frame.pack(fill="x", pady=(4, 4))
        pwd_frame.columnconfigure(0, weight=1)

        self.pwd_var = ctk.StringVar()
        self.pwd_entry = ctk.CTkEntry(
            pwd_frame, textvariable=self.pwd_var,
            placeholder_text="••••••••",
            show="•", height=42, corner_radius=10,
            border_color=CLR["border"],
            font=FONT["body"],
        )
        self.pwd_entry.grid(row=0, column=0, sticky="ew")

        self._show_pwd = False
        self.eye_btn = ctk.CTkButton(
            pwd_frame, text="👁", width=42, height=42,
            corner_radius=10, fg_color=CLR["border"],
            text_color=CLR["text"], hover_color="#D1D5DB",
            command=self._toggle_password,
        )
        self.eye_btn.grid(row=0, column=1, padx=(6, 0))

        # Forgot password
        ctk.CTkButton(
            inner, text="Forgot Password?",
            fg_color="transparent", hover=False,
            font=FONT["small"], text_color=CLR["secondary"],
            anchor="e",
            command=lambda: self.navigate("forgot"),
        ).pack(anchor="e", pady=(0, 16))

        # Error label
        self.error_label = ctk.CTkLabel(
            inner, text="", font=FONT["small"],
            text_color=CLR["error"],
        )
        self.error_label.pack(pady=(0, 6))

        # Login button
        self.login_btn = ctk.CTkButton(
            inner,
            text="Sign In  →",
            height=46,
            corner_radius=12,
            fg_color=CLR["primary"],
            hover_color=CLR["primary_dark"],
            font=("Segoe UI", 13, "bold"),
            command=self._handle_login,
        )
        self.login_btn.pack(fill="x", pady=(0, 12))

        # Divider
        div = ctk.CTkFrame(inner, fg_color="transparent")
        div.pack(fill="x", pady=4)
        ctk.CTkFrame(div, height=1, fg_color=CLR["border"]).pack(
            side="left", expand=True, fill="x", padx=(0, 8))
        ctk.CTkLabel(div, text="or", font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="left")
        ctk.CTkFrame(div, height=1, fg_color=CLR["border"]).pack(
            side="left", expand=True, fill="x", padx=(8, 0))

        # Register button
        ctk.CTkButton(
            inner,
            text="Create New Account",
            height=46,
            corner_radius=12,
            fg_color="transparent",
            border_width=2,
            border_color=CLR["primary"],
            text_color=CLR["primary"],
            hover_color=CLR["primary_light"],
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.navigate("register"),
        ).pack(fill="x", pady=(10, 0))

        # Demo credentials hint
        hint = ctk.CTkFrame(inner, fg_color=CLR["secondary_lt"],
                            corner_radius=8)
        hint.pack(fill="x", pady=(14, 0))
        ctk.CTkLabel(
            hint,
            text="🔑  Admin: admin@evcharge.com  |  Admin@123",
            font=FONT["tiny"],
            text_color=CLR["secondary"],
        ).pack(pady=6)

        # Bind Enter key
        self.email_entry.bind("<Return>", lambda e: self.pwd_entry.focus())
        self.pwd_entry.bind("<Return>",   lambda e: self._handle_login())

    # ------------------------------------------------------------------
    def _toggle_password(self) -> None:
        self._show_pwd = not self._show_pwd
        self.pwd_entry.configure(show="" if self._show_pwd else "•")

    def _handle_login(self) -> None:
        email = self.email_var.get().strip()
        pwd   = self.pwd_var.get()

        self.error_label.configure(text="")
        self.login_btn.configure(state="disabled", text="Signing in...")

        success, message, user = auth.login_user(email, pwd)
        self.login_btn.configure(state="normal", text="Sign In  →")

        if success:
            auth.start_session(user)
            # Navigate to admin or user dashboard
            dest = "admin_dashboard" if user.get("Role") == "admin" else "dashboard"
            self.navigate(dest, user=user)
        else:
            self.error_label.configure(text=f"⚠  {message}")
            self.pwd_entry.delete(0, "end")


class ForgotPasswordPage(ctk.CTkFrame):
    """Simple password reset page."""

    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate = navigate_callback
        self._build_ui()

    def _build_ui(self) -> None:
        self.place(relx=0.5, rely=0.5, anchor="center")

        card = ctk.CTkFrame(self, fg_color=CLR["bg_card"], corner_radius=20,
                            border_width=1, border_color=CLR["border"])
        card.pack(padx=40, pady=40)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=40, pady=40)

        ctk.CTkLabel(inner, text="🔒 Reset Password",
                     font=FONT["h3"], text_color=CLR["text"]).pack(pady=(0, 4))
        ctk.CTkLabel(inner,
                     text="Enter your email and new password",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(pady=(0, 20))

        for label, var_name, placeholder, show in [
            ("Email Address",    "email_var",   "you@example.com", ""),
            ("New Password",     "pwd_var",     "••••••••",        "•"),
            ("Confirm Password", "cpwd_var",    "••••••••",        "•"),
        ]:
            ctk.CTkLabel(inner, text=label, font=FONT["small"],
                         text_color=CLR["text"]).pack(anchor="w")
            var = ctk.StringVar()
            setattr(self, var_name, var)
            ctk.CTkEntry(inner, textvariable=var,
                         placeholder_text=placeholder, show=show,
                         height=40, corner_radius=10, width=320,
                         font=FONT["body"]).pack(pady=(4, 10))

        self.msg_label = ctk.CTkLabel(inner, text="", font=FONT["small"],
                                      text_color=CLR["error"])
        self.msg_label.pack()

        ctk.CTkButton(
            inner, text="Reset Password", height=44, corner_radius=10,
            fg_color=CLR["primary"], hover_color=CLR["primary_dark"],
            font=FONT["h4"], width=320,
            command=self._handle_reset,
        ).pack(pady=(8, 6))

        ctk.CTkButton(
            inner, text="← Back to Login",
            fg_color="transparent", hover=False,
            text_color=CLR["secondary"], font=FONT["small"],
            command=lambda: self.navigate("login"),
        ).pack()

    def _handle_reset(self) -> None:
        from auth import forgot_password_reset
        ok, msg = forgot_password_reset(
            self.email_var.get(),
            self.pwd_var.get(),
            self.cpwd_var.get(),
        )
        color = CLR["success"] if ok else CLR["error"]
        self.msg_label.configure(text=msg, text_color=color)
        if ok:
            self.after(1500, lambda: self.navigate("login"))
