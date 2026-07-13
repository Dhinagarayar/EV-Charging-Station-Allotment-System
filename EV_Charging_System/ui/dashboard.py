"""
ui/dashboard.py - User Dashboard
EV Charging Station Allotment System
Sidebar navigation + content area with home overview cards.
"""
import customtkinter as ctk
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT, status_color
from utils.theme import tint as _tint
import auth, database as db, booking as bk

# ---------------------------------------------------------------------------
# Sidebar nav items  (icon, label, page_key)
# ---------------------------------------------------------------------------
NAV_ITEMS = [
    ("🏠", "Home",     "home"),
    ("⚡", "Stations", "stations"),
    ("📅", "Bookings", "bookings"),
    ("📜", "History",  "history"),
    ("💳", "Payments", "payments"),
    ("👤", "Profile",  "profile"),
]


class Sidebar(ctk.CTkFrame):
    """Left sidebar with nav buttons and logout."""

    def __init__(self, parent, navigate_callback, active_page="home"):
        super().__init__(parent, fg_color=CLR["sidebar"],
                         corner_radius=0, width=220)
        self.navigate    = navigate_callback
        self.active_page = active_page
        self._buttons    = {}
        self.grid_propagate(False)
        self._build()

    def _build(self) -> None:
        self.pack_propagate(False)

        # Logo
        logo = ctk.CTkFrame(self, fg_color="#0F172A", corner_radius=0, height=70)
        logo.pack(fill="x")
        logo.pack_propagate(False)
        ctk.CTkLabel(logo, text="⚡ EV Charge",
                     font=("Segoe UI", 16, "bold"),
                     text_color=CLR["primary"]).pack(pady=20)

        # User info
        user = auth.get_current_user() or {}
        info = ctk.CTkFrame(self, fg_color="#1E293B", corner_radius=0, height=64)
        info.pack(fill="x")
        info.pack_propagate(False)
        ctk.CTkLabel(info, text=f"👤  {user.get('Name','User')[:18]}",
                     font=FONT["small"], text_color=CLR["text_white"]).pack(pady=(12, 0))
        ctk.CTkLabel(info, text=user.get("Email","")[:26],
                     font=FONT["tiny"], text_color=CLR["text_muted"]).pack()

        ctk.CTkFrame(self, height=1, fg_color="#334155",
                     corner_radius=0).pack(fill="x", pady=8)

        # Nav buttons
        for icon, label, key in NAV_ITEMS:
            is_active = (key == self.active_page)
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}   {label}",
                anchor="w",
                height=44,
                corner_radius=10,
                fg_color=CLR["primary"] if is_active else "transparent",
                hover_color=CLR["sidebar_hover"],
                text_color=CLR["text_white"],
                font=("Segoe UI", 13, "bold") if is_active else FONT["body"],
                command=lambda k=key: self.navigate(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self._buttons[key] = btn

        # Spacer + Logout
        ctk.CTkFrame(self, fg_color="transparent").pack(expand=True, fill="y")
        ctk.CTkButton(
            self, text="  🚪   Logout",
            anchor="w", height=44, corner_radius=10,
            fg_color="transparent", hover_color="#7F1D1D",
            text_color=CLR["error"], font=FONT["body"],
            command=lambda: self._logout(),
        ).pack(fill="x", padx=12, pady=(0, 16))

    def set_active(self, key: str) -> None:
        for k, btn in self._buttons.items():
            active = (k == key)
            btn.configure(
                fg_color=CLR["primary"] if active else "transparent",
                font=("Segoe UI", 13, "bold") if active else FONT["body"],
            )
        self.active_page = key

    def _logout(self) -> None:
        auth.end_session()
        self.navigate("login")


# ---------------------------------------------------------------------------
# Reusable stat card
# ---------------------------------------------------------------------------
def make_stat_card(parent, icon, title, value, color=CLR["primary"],
                   row=0, col=0) -> ctk.CTkFrame:
    card = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                        corner_radius=14,
                        border_width=1, border_color=CLR["border"])
    card.grid(row=row, column=col, padx=10, pady=10, sticky="ew")

    top = ctk.CTkFrame(card, fg_color="transparent")
    top.pack(fill="x", padx=16, pady=(14, 4))

    icon_frame = ctk.CTkFrame(top, fg_color=_tint(color),
                               corner_radius=10, width=44, height=44)
    icon_frame.pack(side="left")
    icon_frame.pack_propagate(False)
    ctk.CTkLabel(icon_frame, text=icon,
                 font=("Segoe UI Emoji", 20),
                 text_color=color).place(relx=0.5, rely=0.5, anchor="center")

    ctk.CTkFrame(top, fg_color="transparent").pack(side="left", expand=True)

    ctk.CTkLabel(card, text=str(value),
                 font=("Segoe UI", 22, "bold"),
                 text_color=CLR["text"]).pack(padx=16, anchor="w")
    ctk.CTkLabel(card, text=title,
                 font=FONT["small"],
                 text_color=CLR["text_muted"]).pack(padx=16, anchor="w", pady=(0, 14))
    return card


# ---------------------------------------------------------------------------
# Home content panel
# ---------------------------------------------------------------------------
class HomePanel(ctk.CTkFrame):
    """Dashboard home – overview cards + recent bookings + notifications."""

    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate = navigate_callback
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"])
        scroll.pack(fill="both", expand=True)
        scroll.grid_columnconfigure(0, weight=1)

        user = auth.get_current_user() or {}

        # Welcome header
        hdr = ctk.CTkFrame(scroll, fg_color=CLR["sidebar"], corner_radius=14)
        hdr.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(hdr, text="⚡",
                     font=("Segoe UI Emoji", 36),
                     text_color=CLR["accent"]).grid(row=0, column=0,
                                                    rowspan=2, padx=20, pady=16)
        ctk.CTkLabel(hdr,
                     text=f"Welcome back, {user.get('Name','User')}!",
                     font=FONT["h3"], text_color=CLR["text_white"]).grid(
                         row=0, column=1, sticky="w", padx=0, pady=(16, 2))
        ctk.CTkLabel(hdr,
                     text="Manage your EV charging from one place.",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).grid(
                         row=1, column=1, sticky="w", pady=(0, 16))

        ctk.CTkButton(hdr, text="Book a Charger  →",
                      height=38, corner_radius=10,
                      fg_color=CLR["primary"],
                      hover_color=CLR["primary_dark"],
                      font=FONT["h4"],
                      command=lambda: self.navigate("stations"),
                      ).grid(row=0, column=2, rowspan=2, padx=20)

        # Stat cards
        stats_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        stats_frame.grid(row=1, column=0, padx=10, pady=4, sticky="ew")
        for i in range(4):
            stats_frame.grid_columnconfigure(i, weight=1)

        uid         = user.get("UserID")
        bookings    = db.get_bookings_by_user(uid) if uid else []
        active_bk   = next((b for b in bookings if b["Status"] == "Active"), None)
        history     = db.get_history_by_user(uid) if uid else []
        notifs      = db.get_notifications(uid) if uid else []
        unread      = sum(1 for n in notifs if not n["IsRead"])

        make_stat_card(stats_frame, "📅", "Total Bookings",
                       len(bookings), CLR["secondary"], 0, 0)
        make_stat_card(stats_frame, "⚡", "Active Session",
                       "Yes" if active_bk else "None", CLR["primary"], 0, 1)
        make_stat_card(stats_frame, "📜", "Charging Sessions",
                       len(history), CLR["accent"], 0, 2)
        make_stat_card(stats_frame, "🔔", "Notifications",
                       unread, CLR["error"] if unread else CLR["text_muted"], 0, 3)

        # Active booking banner
        if active_bk:
            self._active_booking_card(scroll, active_bk)

        # Recent bookings table
        self._recent_bookings(scroll, bookings[:5])

        # Notifications
        self._notifications_panel(scroll, notifs[:6])

    def _active_booking_card(self, parent, booking) -> None:
        card = ctk.CTkFrame(parent, fg_color="#DCFCE7",
                            corner_radius=14, border_width=1,
                            border_color=CLR["primary"])
        card.grid(row=2, column=0, padx=20, pady=8, sticky="ew")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="⚡",
                     font=("Segoe UI Emoji", 28),
                     text_color=CLR["primary"]).grid(row=0, column=0,
                                                      rowspan=2, padx=16, pady=12)
        ctk.CTkLabel(card, text="Active Charging Session",
                     font=FONT["h4"], text_color=CLR["primary"]).grid(
                         row=0, column=1, sticky="w", pady=(12, 0))
        ctk.CTkLabel(card,
                     text=f"Station: {booking.get('StationName','N/A')}  |  "
                          f"Slot: {booking.get('SlotNumber','?')}  |  "
                          f"Charger: {booking.get('ChargerType','?')}",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).grid(
                         row=1, column=1, sticky="w", pady=(0, 12))
        ctk.CTkButton(card, text="View Live →",
                      height=34, corner_radius=8,
                      fg_color=CLR["primary"],
                      hover_color=CLR["primary_dark"],
                      font=FONT["small"],
                      command=lambda: self.navigate("charging",
                                                    booking_id=booking["BookingID"]),
                      ).grid(row=0, column=2, rowspan=2, padx=16)

    def _recent_bookings(self, parent, bookings) -> None:
        sec = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                           corner_radius=14, border_width=1,
                           border_color=CLR["border"])
        sec.grid(row=3, column=0, padx=20, pady=8, sticky="ew")
        sec.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(sec, text="📅  Recent Bookings",
                     font=FONT["h4"], text_color=CLR["text"]).grid(
                         row=0, column=0, padx=16, pady=(14, 8), sticky="w")

        if not bookings:
            ctk.CTkLabel(sec, text="No bookings yet. Book your first slot!",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).grid(
                             row=1, column=0, padx=16, pady=(0, 14))
            return

        headers = ["Booking ID", "Station", "Date", "Charger", "Status", "Cost"]
        hdr_row = ctk.CTkFrame(sec, fg_color=CLR["primary_light"], corner_radius=8)
        hdr_row.grid(row=1, column=0, padx=12, pady=(0, 4), sticky="ew")
        for i, h in enumerate(headers):
            hdr_row.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr_row, text=h, font=FONT["small"],
                         text_color=CLR["primary"]).grid(
                             row=0, column=i, padx=8, pady=6, sticky="w")

        for r_idx, b in enumerate(bookings):
            bg = CLR["bg"] if r_idx % 2 == 0 else CLR["bg_card"]
            row_f = ctk.CTkFrame(sec, fg_color=bg, corner_radius=0)
            row_f.grid(row=r_idx + 2, column=0, padx=12, sticky="ew")
            vals = [
                f"#{b['BookingID']}",
                b.get("StationName", "")[:20],
                b.get("BookingTime", "")[:10],
                b.get("ChargerType", ""),
                b.get("Status", ""),
                f"₹{b.get('EstimatedCost', 0):.0f}",
            ]
            for i, v in enumerate(vals):
                row_f.grid_columnconfigure(i, weight=1)
                color = status_color(v) if v in ("Active","Waiting","Completed",
                                                  "Cancelled","Pending") else CLR["text"]
                ctk.CTkLabel(row_f, text=v, font=FONT["tiny"],
                             text_color=color).grid(
                                 row=0, column=i, padx=8, pady=5, sticky="w")

        ctk.CTkButton(sec, text="View All Bookings →",
                      fg_color="transparent", hover=False,
                      text_color=CLR["secondary"], font=FONT["small"],
                      command=lambda: self.navigate("bookings"),
                      ).grid(row=len(bookings) + 2, column=0,
                             padx=16, pady=(4, 12), sticky="e")

    def _notifications_panel(self, parent, notifs) -> None:
        sec = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                           corner_radius=14, border_width=1,
                           border_color=CLR["border"])
        sec.grid(row=4, column=0, padx=20, pady=(8, 20), sticky="ew")

        ctk.CTkLabel(sec, text="🔔  Notifications",
                     font=FONT["h4"], text_color=CLR["text"]).pack(
                         padx=16, pady=(14, 8), anchor="w")

        if not notifs:
            ctk.CTkLabel(sec, text="No notifications.",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(padx=16, pady=(0, 14))
            return

        for n in notifs:
            bg  = CLR["primary_light"] if not n["IsRead"] else CLR["bg"]
            row = ctk.CTkFrame(sec, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=12, pady=3)
            dot = "🔵" if not n["IsRead"] else "⚪"
            ctk.CTkLabel(row, text=dot,
                         font=("Segoe UI Emoji", 10)).pack(side="left", padx=(10, 4), pady=8)
            ctk.CTkLabel(row, text=n["Message"][:80],
                         font=FONT["tiny"],
                         text_color=CLR["text"],
                         wraplength=500, justify="left").pack(side="left", pady=8)
            ctk.CTkLabel(row, text=n.get("CreatedAt", "")[:16],
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack(side="right", padx=10)

        uid = (auth.get_current_user() or {}).get("UserID")
        if uid:
            ctk.CTkButton(sec, text="Mark all read",
                          fg_color="transparent", hover=False,
                          text_color=CLR["secondary"], font=FONT["tiny"],
                          command=lambda: db.mark_notifications_read(uid),
                          ).pack(anchor="e", padx=16, pady=(0, 10))


# ---------------------------------------------------------------------------
# Profile Panel
# ---------------------------------------------------------------------------
class ProfilePanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"])
        self.navigate = navigate_callback
        self._build()

    def _build(self) -> None:
        user     = auth.get_current_user() or {}
        uid      = user.get("UserID")
        vehicles = db.get_vehicles_by_user(uid) if uid else []

        ctk.CTkLabel(self, text="👤  My Profile",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        # Profile card
        card = ctk.CTkFrame(self, fg_color=CLR["bg_card"], corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        card.pack(fill="x", padx=24, pady=10)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=24, pady=20, fill="x")

        # Avatar
        av = ctk.CTkFrame(inner, fg_color=CLR["primary"],
                          corner_radius=40, width=72, height=72)
        av.pack(side="left", padx=(0, 20))
        av.pack_propagate(False)
        ctk.CTkLabel(av, text=user.get("Name", "U")[0].upper(),
                     font=("Segoe UI", 28, "bold"),
                     text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        info = ctk.CTkFrame(inner, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(info, text=user.get("Name", ""),
                     font=FONT["h3"],
                     text_color=CLR["text"]).pack(anchor="w")
        ctk.CTkLabel(info, text=user.get("Email", ""),
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(anchor="w")
        ctk.CTkLabel(info, text=f"📱 {user.get('Phone','')}",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(anchor="w")
        if user.get("IsVIP"):
            ctk.CTkLabel(info, text="⭐ VIP Member",
                         font=FONT["small"],
                         text_color=CLR["accent"]).pack(anchor="w")

        # Edit form
        edit = ctk.CTkFrame(self, fg_color=CLR["bg_card"], corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        edit.pack(fill="x", padx=24, pady=10)
        inner2 = ctk.CTkFrame(edit, fg_color="transparent")
        inner2.pack(padx=24, pady=20, fill="x")
        ctk.CTkLabel(inner2, text="✏️  Edit Profile",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 12))

        self.name_var  = ctk.StringVar(value=user.get("Name", ""))
        self.phone_var = ctk.StringVar(value=user.get("Phone", ""))

        for lbl, var, ph in [("Name", self.name_var, "Full name"),
                              ("Phone", self.phone_var, "10-digit phone")]:
            ctk.CTkLabel(inner2, text=lbl, font=FONT["small"],
                         text_color=CLR["text"]).pack(anchor="w")
            ctk.CTkEntry(inner2, textvariable=var,
                         placeholder_text=ph, height=40, corner_radius=10,
                         font=FONT["body"]).pack(fill="x", pady=(4, 10))

        self.profile_msg = ctk.CTkLabel(inner2, text="",
                                        font=FONT["small"],
                                        text_color=CLR["success"])
        self.profile_msg.pack()
        ctk.CTkButton(inner2, text="Save Changes",
                      height=40, corner_radius=10,
                      fg_color=CLR["primary"],
                      hover_color=CLR["primary_dark"],
                      font=FONT["h4"],
                      command=self._save_profile).pack(fill="x", pady=(6, 0))

        # Vehicles
        veh = ctk.CTkFrame(self, fg_color=CLR["bg_card"], corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        veh.pack(fill="x", padx=24, pady=(10, 20))
        ctk.CTkLabel(veh, text="🚗  My Vehicles",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(padx=16, pady=(14, 8), anchor="w")
        for v in vehicles:
            row = ctk.CTkFrame(veh, fg_color=CLR["bg"], corner_radius=8)
            row.pack(fill="x", padx=12, pady=4)
            ctk.CTkLabel(row,
                         text=f"🚘  {v['VehicleNumber']}  |  {v['VehicleType']}  |  "
                              f"{v['BatteryCapacity']} kWh",
                         font=FONT["small"],
                         text_color=CLR["text"]).pack(padx=12, pady=8, anchor="w")
        if not vehicles:
            ctk.CTkLabel(veh, text="No vehicles registered.",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(padx=16, pady=(0, 14))

    def _save_profile(self) -> None:
        uid = (auth.get_current_user() or {}).get("UserID")
        if not uid:
            return
        ok, msg = auth.update_profile(uid, self.name_var.get(), self.phone_var.get())
        color   = CLR["success"] if ok else CLR["error"]
        self.profile_msg.configure(text=f"{'✅' if ok else '⚠'}  {msg}",
                                   text_color=color)


# ---------------------------------------------------------------------------
# Bookings List Panel
# ---------------------------------------------------------------------------
class BookingsPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"])
        self.navigate = navigate_callback
        self._build()

    def _build(self) -> None:
        user     = auth.get_current_user() or {}
        uid      = user.get("UserID")
        bookings = db.get_bookings_by_user(uid) if uid else []

        ctk.CTkLabel(self, text="📅  My Bookings",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        # Status filter
        fil = ctk.CTkFrame(self, fg_color="transparent")
        fil.pack(fill="x", padx=24, pady=8)
        self.filter_var = ctk.StringVar(value="All")
        for status in ["All", "Active", "Waiting", "Completed", "Cancelled", "Pending"]:
            ctk.CTkButton(
                fil, text=status, height=32, corner_radius=16, width=90,
                fg_color=status_color(status) if status != "All" else CLR["secondary"],
                hover_color=CLR["border"],
                font=FONT["tiny"],
                command=lambda s=status: self._filter(s),
            ).pack(side="left", padx=4)

        self.list_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="x", padx=24)
        self._all_bookings = bookings
        self._render_bookings(bookings)

    def _filter(self, status: str) -> None:
        if status == "All":
            self._render_bookings(self._all_bookings)
        else:
            self._render_bookings([b for b in self._all_bookings
                                   if b["Status"] == status])

    def _render_bookings(self, bookings) -> None:
        for w in self.list_frame.winfo_children():
            w.destroy()
        if not bookings:
            ctk.CTkLabel(self.list_frame, text="No bookings found.",
                         font=FONT["body"],
                         text_color=CLR["text_muted"]).pack(pady=20)
            return
        for b in bookings:
            self._booking_card(self.list_frame, b)

    def _booking_card(self, parent, b) -> None:
        clr = status_color(b["Status"])
        card = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                            corner_radius=12,
                            border_width=2, border_color=clr)
        card.pack(fill="x", pady=6)
        card.grid_columnconfigure(1, weight=1)

        # Color strip
        strip = ctk.CTkFrame(card, fg_color=clr, corner_radius=0, width=6)
        strip.grid(row=0, column=0, rowspan=3, sticky="ns")

        ctk.CTkLabel(card,
                     text=f"Booking #{b['BookingID']}  •  {b.get('StationName','')}",
                     font=FONT["h4"],
                     text_color=CLR["text"]).grid(row=0, column=1, padx=12,
                                                   pady=(10, 2), sticky="w")
        ctk.CTkLabel(card,
                     text=f"📅 {b.get('BookingTime','')[:16]}  |  "
                          f"🔌 {b.get('ChargerType','')}  |  "
                          f"🚘 {b.get('VehicleNumber','')}  |  "
                          f"💰 ₹{b.get('EstimatedCost',0):.0f}",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).grid(row=1, column=1, padx=12,
                                                         sticky="w")

        status_lbl = ctk.CTkLabel(card, text=b["Status"],
                                  font=FONT["small"],
                                  text_color="white",
                                  fg_color=clr, corner_radius=8)
        status_lbl.grid(row=0, column=2, padx=12, pady=(10, 2))

        if b["Status"] == "Active":
            ctk.CTkButton(card, text="View Live",
                          height=28, corner_radius=8,
                          fg_color=CLR["primary"],
                          hover_color=CLR["primary_dark"],
                          font=FONT["tiny"],
                          command=lambda bid=b["BookingID"]: self.navigate(
                              "charging", booking_id=bid),
                          ).grid(row=1, column=2, padx=12, pady=(0, 10))
        elif b["Status"] in ("Pending", "Waiting"):
            ctk.CTkButton(card, text="Cancel",
                          height=28, corner_radius=8,
                          fg_color=CLR["error"],
                          hover_color="#B91C1C",
                          font=FONT["tiny"],
                          command=lambda bid=b["BookingID"]: self._cancel(bid),
                          ).grid(row=1, column=2, padx=12, pady=(0, 10))

    def _cancel(self, bid: int) -> None:
        uid = (auth.get_current_user() or {}).get("UserID")
        ok, msg = bk.cancel_booking(bid, uid)
        # Refresh
        self._build()
