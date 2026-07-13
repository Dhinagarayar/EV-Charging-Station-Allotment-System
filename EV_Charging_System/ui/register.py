"""
ui/register.py - Registration Page
EV Charging Station Allotment System

Scrollable two-column form with all required fields,
real-time validation, and modern card design.
"""

import customtkinter as ctk
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import auth


VEHICLE_TYPES   = ["Two-Wheeler", "Four-Wheeler", "Bus", "Truck"]
BATTERY_OPTIONS = {
    "Two-Wheeler":   [("3 kWh  (Scooter/Bike)",      3.0),
                      ("5 kWh  (Premium Scooter)",    5.0)],
    "Four-Wheeler":  [("30 kWh  (Entry Level)",      30.0),
                      ("40 kWh  (Compact EV)",       40.0),
                      ("60 kWh  (Mid Range)",        60.0),
                      ("82 kWh  (Long Range)",       82.0),
                      ("100 kWh (Performance)",     100.0)],
    "Bus":           [("120 kWh (City Bus)",        120.0),
                      ("180 kWh (Long Route Bus)",  180.0)],
    "Truck":         [("150 kWh (Light Truck)",     150.0),
                      ("200 kWh (Heavy Truck)",     200.0)],
}


class RegisterPage(ctk.CTkFrame):
    """Full registration form page."""

    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate = navigate_callback
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Scrollable outer wrapper
        scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"],
                                        scrollbar_button_color=CLR["border"])
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        # Header bar
        header = ctk.CTkFrame(scroll, fg_color=CLR["sidebar"], corner_radius=0, height=70)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            header, text="← Back",
            fg_color="transparent", hover_color=CLR["sidebar_hover"],
            text_color=CLR["text_white"], font=FONT["body"], width=80,
            command=lambda: self.navigate("login"),
        ).grid(row=0, column=0, padx=16, pady=16)

        ctk.CTkLabel(
            header, text="⚡ Create Your Account",
            font=FONT["h3"], text_color=CLR["text_white"],
        ).grid(row=0, column=1, pady=16)

        # Main card
        card = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                            corner_radius=16,
                            border_width=1, border_color=CLR["border"])
        card.grid(row=1, column=0, padx=60, pady=24, sticky="ew")
        card.grid_columnconfigure((0, 1), weight=1)

        self._build_form(card)

    # ------------------------------------------------------------------
    def _build_form(self, parent) -> None:
        # Section: Personal Details
        self._section_header(parent, 0, "👤  Personal Details")

        self.name_var  = self._field(parent, 1, 0, "Full Name *",
                                     "Enter your full name")
        self.email_var = self._field(parent, 1, 1, "Email Address *",
                                     "you@example.com")
        self.phone_var = self._field(parent, 2, 0, "Phone Number *",
                                     "10-digit mobile number")

        # Section: Account Security
        self._section_header(parent, 3, "🔒  Account Security")

        self.pwd_var   = self._field(parent, 4, 0, "Password *",
                                     "Min 8 chars, A-Z, 0-9, special", show="•")
        self.cpwd_var  = self._field(parent, 4, 1, "Confirm Password *",
                                     "Re-enter password", show="•")

        # Password strength bar
        str_frame = ctk.CTkFrame(parent, fg_color="transparent")
        str_frame.grid(row=5, column=0, columnspan=2, padx=20, sticky="ew")
        ctk.CTkLabel(str_frame, text="Password strength:",
                     font=FONT["tiny"], text_color=CLR["text_muted"]).pack(side="left")
        self.strength_bar = ctk.CTkProgressBar(
            str_frame, height=6, corner_radius=3,
            progress_color=CLR["error"], fg_color=CLR["border"], width=160)
        self.strength_bar.set(0)
        self.strength_bar.pack(side="left", padx=8)
        self.strength_label = ctk.CTkLabel(str_frame, text="",
                                           font=FONT["tiny"], text_color=CLR["error"])
        self.strength_label.pack(side="left")
        self.pwd_var.trace_add("write", lambda *_: self._update_strength())

        # Section: Vehicle Details
        self._section_header(parent, 6, "🚗  Vehicle Details")

        self.vnumber_var = self._field(parent, 7, 0, "Vehicle Number *",
                                       "e.g. KA01AB1234")

        # Vehicle type dropdown
        vtype_frame = ctk.CTkFrame(parent, fg_color="transparent")
        vtype_frame.grid(row=7, column=1, padx=20, pady=8, sticky="ew")
        ctk.CTkLabel(vtype_frame, text="Vehicle Type *",
                     font=FONT["small"], text_color=CLR["text"]).pack(anchor="w")
        self.vtype_var = ctk.StringVar(value=VEHICLE_TYPES[1])
        self.vtype_menu = ctk.CTkOptionMenu(
            vtype_frame,
            values=VEHICLE_TYPES,
            variable=self.vtype_var,
            height=40, corner_radius=10,
            fg_color=CLR["border"],
            button_color=CLR["primary"],
            button_hover_color=CLR["primary_dark"],
            text_color=CLR["text"],
            font=FONT["body"],
            command=self._on_vtype_change,
        )
        self.vtype_menu.pack(fill="x", pady=(4, 0))

        # Battery capacity dropdown
        batt_frame = ctk.CTkFrame(parent, fg_color="transparent")
        batt_frame.grid(row=8, column=0, padx=20, pady=8, sticky="ew")
        ctk.CTkLabel(batt_frame, text="Battery Capacity *",
                     font=FONT["small"], text_color=CLR["text"]).pack(anchor="w")
        self.batt_label_var = ctk.StringVar()
        self.batt_menu = ctk.CTkOptionMenu(
            batt_frame,
            values=[],
            variable=self.batt_label_var,
            height=40, corner_radius=10,
            fg_color=CLR["border"],
            button_color=CLR["primary"],
            button_hover_color=CLR["primary_dark"],
            text_color=CLR["text"],
            font=FONT["body"],
        )
        self.batt_menu.pack(fill="x", pady=(4, 0))
        self._on_vtype_change(VEHICLE_TYPES[1])

        # Terms checkbox
        terms_frame = ctk.CTkFrame(parent, fg_color="transparent")
        terms_frame.grid(row=9, column=0, columnspan=2, padx=20, pady=4, sticky="w")
        self.terms_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            terms_frame,
            text="I agree to the Terms and Conditions",
            variable=self.terms_var,
            font=FONT["small"],
            text_color=CLR["text_muted"],
            checkmark_color=CLR["primary"],
            fg_color=CLR["primary"],
        ).pack(side="left")

        # Error / success message
        self.msg_label = ctk.CTkLabel(parent, text="",
                                      font=FONT["small"],
                                      text_color=CLR["error"])
        self.msg_label.grid(row=10, column=0, columnspan=2, pady=(4, 0))

        # Register button
        self.reg_btn = ctk.CTkButton(
            parent,
            text="Create Account  →",
            height=48, corner_radius=12,
            fg_color=CLR["primary"], hover_color=CLR["primary_dark"],
            font=("Segoe UI", 14, "bold"),
            command=self._handle_register,
        )
        self.reg_btn.grid(row=11, column=0, columnspan=2,
                          padx=20, pady=(12, 8), sticky="ew")

        ctk.CTkButton(
            parent,
            text="Already have an account? Sign In",
            fg_color="transparent", hover=False,
            text_color=CLR["secondary"], font=FONT["small"],
            command=lambda: self.navigate("login"),
        ).grid(row=12, column=0, columnspan=2, pady=(0, 16))

    # ------------------------------------------------------------------
    def _section_header(self, parent, row: int, title: str) -> None:
        frame = ctk.CTkFrame(parent, fg_color=CLR["primary_light"],
                             corner_radius=8, height=36)
        frame.grid(row=row, column=0, columnspan=2,
                   padx=20, pady=(16, 4), sticky="ew")
        frame.grid_propagate(False)
        ctk.CTkLabel(frame, text=title, font=FONT["h4"],
                     text_color=CLR["primary"]).pack(side="left", padx=12, pady=6)

    def _field(self, parent, row, col, label, placeholder,
               show="") -> ctk.StringVar:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, padx=20, pady=8, sticky="ew")
        ctk.CTkLabel(frame, text=label, font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        var = ctk.StringVar()
        ctk.CTkEntry(
            frame, textvariable=var,
            placeholder_text=placeholder,
            show=show, height=40, corner_radius=10,
            border_color=CLR["border"],
            font=FONT["body"],
        ).pack(fill="x", pady=(4, 0))
        return var

    # ------------------------------------------------------------------
    def _on_vtype_change(self, vtype: str) -> None:
        options = BATTERY_OPTIONS.get(vtype, [])
        labels  = [o[0] for o in options]
        self.batt_menu.configure(values=labels)
        if labels:
            self.batt_label_var.set(labels[0])

    def _get_battery_kwh(self) -> float:
        vtype   = self.vtype_var.get()
        label   = self.batt_label_var.get()
        options = BATTERY_OPTIONS.get(vtype, [])
        for lbl, kwh in options:
            if lbl == label:
                return kwh
        return 0.0

    def _update_strength(self) -> None:
        pwd = self.pwd_var.get()
        score = 0
        import re
        if len(pwd) >= 8:            score += 1
        if re.search(r"[A-Z]", pwd): score += 1
        if re.search(r"[a-z]", pwd): score += 1
        if re.search(r"\d", pwd):    score += 1
        if re.search(r"[!@#$%^&*]", pwd): score += 1

        colours = [CLR["error"], CLR["error"], CLR["warning"],
                   CLR["accent"], CLR["success"]]
        labels  = ["", "Weak", "Fair", "Good", "Strong"]
        self.strength_bar.set(score / 5)
        self.strength_bar.configure(progress_color=colours[score])
        self.strength_label.configure(
            text=labels[score], text_color=colours[score]
        )

    # ------------------------------------------------------------------
    def _handle_register(self) -> None:
        if not self.terms_var.get():
            self.msg_label.configure(
                text="⚠  Please accept the terms and conditions.",
                text_color=CLR["error"]
            )
            return

        self.reg_btn.configure(state="disabled", text="Creating account...")
        self.msg_label.configure(text="")

        success, message = auth.register_user(
            name             = self.name_var.get(),
            email            = self.email_var.get(),
            phone            = self.phone_var.get(),
            password         = self.pwd_var.get(),
            confirm_password = self.cpwd_var.get(),
            vehicle_number   = self.vnumber_var.get(),
            vehicle_type     = self.vtype_var.get(),
            battery_capacity = self._get_battery_kwh(),
        )

        self.reg_btn.configure(state="normal", text="Create Account  →")

        color = CLR["success"] if success else CLR["error"]
        icon  = "✅" if success else "⚠"
        self.msg_label.configure(text=f"{icon}  {message}", text_color=color)

        if success:
            self.after(1800, lambda: self.navigate("login"))
