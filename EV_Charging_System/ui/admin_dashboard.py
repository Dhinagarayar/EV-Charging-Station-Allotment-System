"""
ui/admin_dashboard.py - Admin Dashboard
EV Charging Station Allotment System
KPI cards, analytics charts, station/user/booking management tables.
"""
import customtkinter as ctk
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT, status_color
from utils.theme import tint as _tint
import admin as adm
import analytics
import auth

# Matplotlib embedding helper
def embed_chart(parent, fig, row=0, col=0,
                padx=8, pady=8, sticky="nsew") -> None:
    try:
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.grid(row=row, column=col, padx=padx, pady=pady, sticky=sticky)
    except Exception as e:
        ctk.CTkLabel(parent, text=f"Chart error: {e}",
                     font=FONT["tiny"],
                     text_color=CLR["error"]).grid(row=row, column=col)


# ---------------------------------------------------------------------------
# Admin sidebar
# ---------------------------------------------------------------------------
ADMIN_NAV = [
    ("📊", "Overview",   "overview"),
    ("⚡", "Stations",   "a_stations"),
    ("👥", "Users",      "a_users"),
    ("📅", "Bookings",   "a_bookings"),
    ("💰", "Revenue",    "a_revenue"),
    ("📈", "Analytics",  "a_analytics"),
    ("🔔", "Monitoring", "a_monitor"),
]


class AdminSidebar(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback, active="overview"):
        super().__init__(parent, fg_color=CLR["sidebar"],
                         corner_radius=0, width=220)
        self.navigate = navigate_callback
        self._active  = active
        self._buttons = {}
        self.pack_propagate(False)
        self._build()

    def _build(self) -> None:
        logo = ctk.CTkFrame(self, fg_color="#0F172A",
                             corner_radius=0, height=70)
        logo.pack(fill="x")
        logo.pack_propagate(False)
        ctk.CTkLabel(logo, text="⚡ EV Admin",
                     font=("Segoe UI", 16, "bold"),
                     text_color=CLR["accent"]).pack(pady=20)

        user = auth.get_current_user() or {}
        info = ctk.CTkFrame(self, fg_color="#1E293B",
                             corner_radius=0, height=54)
        info.pack(fill="x")
        info.pack_propagate(False)
        ctk.CTkLabel(info, text=f"🛡 {user.get('Name','Admin')[:16]}",
                     font=FONT["small"],
                     text_color=CLR["accent"]).pack(pady=(10, 0))
        ctk.CTkLabel(info, text="Administrator",
                     font=FONT["tiny"],
                     text_color=CLR["text_muted"]).pack()

        ctk.CTkFrame(self, height=1, fg_color="#334155",
                     corner_radius=0).pack(fill="x", pady=8)

        for icon, label, key in ADMIN_NAV:
            is_active = (key == self._active)
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}   {label}",
                anchor="w", height=44, corner_radius=10,
                fg_color=CLR["accent"] if is_active else "transparent",
                hover_color=CLR["sidebar_hover"],
                text_color="#111827" if is_active else CLR["text_white"],
                font=("Segoe UI", 13, "bold") if is_active else FONT["body"],
                command=lambda k=key: self.navigate(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self._buttons[key] = btn

        ctk.CTkFrame(self, fg_color="transparent").pack(expand=True, fill="y")
        ctk.CTkButton(
            self, text="  🚪   Logout",
            anchor="w", height=44, corner_radius=10,
            fg_color="transparent", hover_color="#7F1D1D",
            text_color=CLR["error"], font=FONT["body"],
            command=lambda: (auth.end_session(), self.navigate("login")),
        ).pack(fill="x", padx=12, pady=(0, 16))

    def set_active(self, key: str) -> None:
        for k, btn in self._buttons.items():
            active = (k == key)
            btn.configure(
                fg_color=CLR["accent"] if active else "transparent",
                text_color="#111827" if active else CLR["text_white"],
                font=("Segoe UI", 13, "bold") if active else FONT["body"],
            )


# ---------------------------------------------------------------------------
# Overview Panel – KPI cards + charts
# ---------------------------------------------------------------------------
class AdminOverviewPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=CLR["bg"])
        self._build()

    def _build(self) -> None:
        stats = analytics.get_summary_stats()

        ctk.CTkLabel(self, text="📊  Dashboard Overview",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        # KPI cards row
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.pack(fill="x", padx=16, pady=8)
        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)

        kpis = [
            ("👥", "Total Users",        stats.get("TotalUsers", 0),       CLR["secondary"]),
            ("📅", "Today's Bookings",   stats.get("TodayBookings", 0),    CLR["primary"]),
            ("⚡", "Active Sessions",    stats.get("ActiveSessions", 0),   CLR["success"]),
            ("💰", "Today's Revenue",
             f"₹{stats.get('TodayRevenue',0):.0f}",                       CLR["accent"]),
        ]
        for col, (icon, title, val, color) in enumerate(kpis):
            card = ctk.CTkFrame(cards_frame, fg_color=CLR["bg_card"],
                                corner_radius=14,
                                border_width=1, border_color=CLR["border"])
            card.grid(row=0, column=col, padx=8, pady=4, sticky="ew")
            ib = ctk.CTkFrame(card, fg_color=_tint(color),
                              corner_radius=10, width=46, height=46)
            ib.pack(pady=(16, 8))
            ib.pack_propagate(False)
            ctk.CTkLabel(ib, text=icon,
                         font=("Segoe UI Emoji", 20),
                         text_color=color).place(relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(card, text=str(val),
                         font=("Segoe UI", 24, "bold"),
                         text_color=CLR["text"]).pack()
            ctk.CTkLabel(card, text=title,
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(pady=(0, 16))

        # Second KPI row
        kpis2_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpis2_frame.pack(fill="x", padx=16, pady=4)
        for i in range(4):
            kpis2_frame.grid_columnconfigure(i, weight=1)
        kpis2 = [
            ("🏭", "Total Stations",     stats.get("TotalStations", 0),    CLR["info"]),
            ("🔌", "Total Chargers",     stats.get("TotalChargers", 0),    CLR["primary"]),
            ("✅", "Available Chargers", stats.get("AvailableChargers", 0),CLR["success"]),
            ("🔴", "Occupied Chargers",  stats.get("OccupiedChargers", 0), CLR["error"]),
        ]
        for col, (icon, title, val, color) in enumerate(kpis2):
            card = ctk.CTkFrame(kpis2_frame, fg_color=CLR["bg_card"],
                                corner_radius=14,
                                border_width=1, border_color=CLR["border"])
            card.grid(row=0, column=col, padx=8, pady=4, sticky="ew")
            ctk.CTkLabel(card, text=icon,
                         font=("Segoe UI Emoji", 26),
                         text_color=color).pack(pady=(12, 4))
            ctk.CTkLabel(card, text=str(val),
                         font=("Segoe UI", 20, "bold"),
                         text_color=CLR["text"]).pack()
            ctk.CTkLabel(card, text=title,
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack(pady=(0, 12))

        # Charts row 1
        chart1 = ctk.CTkFrame(self, fg_color="transparent")
        chart1.pack(fill="x", padx=16, pady=8)
        chart1.grid_columnconfigure((0, 1), weight=1)

        for col, (title, fig_fn) in enumerate([
            ("Daily Bookings",    analytics.chart_daily_bookings),
            ("Revenue Trend",     analytics.chart_revenue_trend),
        ]):
            wrap = ctk.CTkFrame(chart1, fg_color=CLR["bg_card"],
                                corner_radius=14,
                                border_width=1, border_color=CLR["border"])
            wrap.grid(row=0, column=col, padx=8, pady=4, sticky="ew")
            ctk.CTkLabel(wrap, text=title, font=FONT["h4"],
                         text_color=CLR["text"]).pack(padx=14, pady=(14, 4), anchor="w")
            try:
                embed_chart(wrap, fig_fn(), row=1, col=0, padx=10, pady=(0, 10))
            except Exception as e:
                ctk.CTkLabel(wrap, text=f"Chart unavailable: {e}",
                             font=FONT["tiny"],
                             text_color=CLR["text_muted"]).pack(pady=10)

        # Charts row 2
        chart2 = ctk.CTkFrame(self, fg_color="transparent")
        chart2.pack(fill="x", padx=16, pady=(4, 16))
        chart2.grid_columnconfigure((0, 1, 2), weight=1)

        for col, (title, fig_fn) in enumerate([
            ("Station Usage",        analytics.chart_station_usage),
            ("Charger Status",       analytics.chart_charger_availability),
            ("Peak Hours",           analytics.chart_peak_hours),
        ]):
            wrap = ctk.CTkFrame(chart2, fg_color=CLR["bg_card"],
                                corner_radius=14,
                                border_width=1, border_color=CLR["border"])
            wrap.grid(row=0, column=col, padx=8, pady=4, sticky="ew")
            ctk.CTkLabel(wrap, text=title, font=FONT["h4"],
                         text_color=CLR["text"]).pack(padx=14, pady=(14, 4), anchor="w")
            try:
                embed_chart(wrap, fig_fn(), row=1, col=0, padx=10, pady=(0, 10))
            except Exception as e:
                ctk.CTkLabel(wrap, text=f"Chart unavailable: {e}",
                             font=FONT["tiny"],
                             text_color=CLR["text_muted"]).pack(pady=10)


# ---------------------------------------------------------------------------
# Admin Stations Panel
# ---------------------------------------------------------------------------
class AdminStationsPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=CLR["bg"])
        self._build()

    def _build(self) -> None:
        for w in self.winfo_children():
            w.destroy()

        ctk.CTkLabel(self, text="⚡  Station Management",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        # Add station form
        form = ctk.CTkFrame(self, fg_color=CLR["bg_card"], corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        form.pack(fill="x", padx=20, pady=10)
        fi = ctk.CTkFrame(form, fg_color="transparent")
        fi.pack(padx=20, pady=16, fill="x")
        fi.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(fi, text="➕  Add New Station",
                     font=FONT["h4"],
                     text_color=CLR["text"]).grid(row=0, column=0, columnspan=4,
                                                   sticky="w", pady=(0, 10))

        fields = [
            ("name_var",    "Station Name *",    "GreenCharge Hub"),
            ("addr_var",    "Address *",          "123 Main Street, City"),
            ("lat_var",     "Latitude",           "12.9716"),
            ("lon_var",     "Longitude",          "77.5946"),
            ("dist_var",    "Distance (km)",      "5.0"),
            ("total_var",   "Total Chargers *",   "10"),
            ("fast_var",    "Fast Chargers *",     "4"),
            ("slow_var",    "Slow Chargers *",     "6"),
            ("price_var",   "Price per kWh (₹) *","8.0"),
            ("rating_var",  "Rating (0-5)",        "4.5"),
        ]
        for idx, (attr, label, ph) in enumerate(fields):
            row_i = idx // 4 + 1
            col_i = idx % 4
            frame = ctk.CTkFrame(fi, fg_color="transparent")
            frame.grid(row=row_i, column=col_i, padx=6, pady=4, sticky="ew")
            ctk.CTkLabel(frame, text=label, font=FONT["tiny"],
                         text_color=CLR["text"]).pack(anchor="w")
            var = ctk.StringVar()
            setattr(self, attr, var)
            ctk.CTkEntry(frame, textvariable=var,
                         placeholder_text=ph, height=36, corner_radius=8,
                         font=FONT["small"]).pack(fill="x", pady=(2, 0))

        self.add_msg = ctk.CTkLabel(fi, text="", font=FONT["small"],
                                    text_color=CLR["success"])
        self.add_msg.grid(row=4, column=0, columnspan=4, pady=(4, 0))
        ctk.CTkButton(fi, text="Add Station", height=40, corner_radius=10,
                      fg_color=CLR["primary"],
                      hover_color=CLR["primary_dark"],
                      font=FONT["h4"],
                      command=self._add_station,
                      ).grid(row=5, column=0, columnspan=4,
                             pady=(8, 0), sticky="ew")

        # Stations table
        ctk.CTkLabel(self, text="All Stations",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(padx=20, pady=(16, 4), anchor="w")
        self._render_table()

    def _render_table(self) -> None:
        stations = adm.get_stations_overview()
        tbl = ctk.CTkFrame(self, fg_color=CLR["bg_card"],
                           corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        tbl.pack(fill="x", padx=20, pady=(0, 20))

        cols = ["ID", "Name", "Address", "Chargers", "Fast",
                "Slow", "Price/kWh", "Rating", "Util%", "Status", "Action"]
        hdr = ctk.CTkFrame(tbl, fg_color=CLR["primary"], corner_radius=8)
        hdr.pack(fill="x", padx=8, pady=(8, 4))
        for i, h in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr, text=h, font=FONT["tiny"],
                         text_color="white").grid(row=0, column=i,
                                                   padx=6, pady=6, sticky="w")

        for idx, s in enumerate(stations):
            bg   = CLR["bg"] if idx % 2 == 0 else CLR["bg_card"]
            row  = ctk.CTkFrame(tbl, fg_color=bg, corner_radius=0)
            row.pack(fill="x", padx=8, pady=1)
            vals = [
                str(s.get("StationID", "")),
                s.get("StationName", "")[:18],
                s.get("Address", "")[:18],
                str(s.get("ChargersAvailable", 0)),
                str(s.get("FastChargers", 0)),
                str(s.get("SlowChargers", 0)),
                f"₹{s.get('PricePerkWh', 0)}",
                f"⭐{s.get('Rating', 0)}",
                f"{s.get('Utilisation%', 0)}%",
                "Active" if s.get("IsActive") else "Inactive",
            ]
            for i, v in enumerate(vals):
                row.grid_columnconfigure(i, weight=1)
                clr = CLR["success"] if v == "Active" else (
                    CLR["error"] if v == "Inactive" else CLR["text"])
                ctk.CTkLabel(row, text=v, font=FONT["tiny"],
                             text_color=clr).grid(row=0, column=i,
                                                   padx=6, pady=5, sticky="w")
            sid = s.get("StationID")
            is_active = bool(s.get("IsActive", 1))
            btn_text  = "Deactivate" if is_active else "Activate"
            btn_color = CLR["error"] if is_active else CLR["success"]
            ctk.CTkButton(row, text=btn_text, height=26, width=80,
                          corner_radius=6, fg_color=btn_color,
                          font=FONT["tiny"],
                          command=lambda s_id=sid, a=is_active: self._toggle_station(s_id, a),
                          ).grid(row=0, column=len(cols) - 1, padx=6, pady=4)

    def _toggle_station(self, sid: int, is_active: bool) -> None:
        adm.update_station(sid, IsActive=0 if is_active else 1)
        self._build()

    def _add_station(self) -> None:
        try:
            ok, msg = adm.add_station(
                name    = self.name_var.get(),
                address = self.addr_var.get(),
                lat     = float(self.lat_var.get() or 0),
                lon     = float(self.lon_var.get() or 0),
                distance= float(self.dist_var.get() or 0),
                total   = int(self.total_var.get() or 0),
                fast    = int(self.fast_var.get() or 0),
                slow    = int(self.slow_var.get() or 0),
                price   = float(self.price_var.get() or 0),
                rating  = float(self.rating_var.get() or 4.0),
            )
        except ValueError as e:
            ok, msg = False, f"Invalid input: {e}"
        color = CLR["success"] if ok else CLR["error"]
        self.add_msg.configure(text=f"{'✅' if ok else '⚠'}  {msg}", text_color=color)
        if ok:
            self.after(800, self._build)


# ---------------------------------------------------------------------------
# Admin Users Panel
# ---------------------------------------------------------------------------
class AdminUsersPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=CLR["bg"])
        self._build()

    def _build(self) -> None:
        for w in self.winfo_children():
            w.destroy()
        ctk.CTkLabel(self, text="👥  User Management",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        srch = ctk.CTkFrame(self, fg_color="transparent")
        srch.pack(fill="x", padx=20, pady=8)
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(srch, textvariable=self.search_var,
                     placeholder_text="🔍  Search users by name / email...",
                     height=38, corner_radius=18, width=300,
                     font=FONT["body"]).pack(side="left")
        ctk.CTkButton(srch, text="Search", height=38, corner_radius=10,
                      fg_color=CLR["primary"],
                      hover_color=CLR["primary_dark"],
                      font=FONT["small"],
                      command=self._search).pack(side="left", padx=8)
        self.msg = ctk.CTkLabel(srch, text="", font=FONT["tiny"],
                                text_color=CLR["success"])
        self.msg.pack(side="left", padx=8)

        users = adm.get_all_users()
        self._render_table(users)

    def _search(self) -> None:
        q = self.search_var.get().strip()
        users = adm.search_users(q) if q else adm.get_all_users()
        for w in self.winfo_children():
            if isinstance(w, ctk.CTkFrame) and w != self.winfo_children()[0]:
                w.destroy()
        self._render_table(users)

    def _render_table(self, users) -> None:
        tbl = ctk.CTkFrame(self, fg_color=CLR["bg_card"],
                           corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        tbl.pack(fill="x", padx=20, pady=(0, 20))

        cols = ["ID", "Name", "Email", "Phone", "Role",
                "Vehicles", "VIP", "Joined", "Actions"]
        hdr = ctk.CTkFrame(tbl, fg_color=CLR["secondary"], corner_radius=8)
        hdr.pack(fill="x", padx=8, pady=(8, 4))
        for i, h in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr, text=h, font=FONT["tiny"],
                         text_color="white").grid(row=0, column=i,
                                                   padx=6, pady=6, sticky="w")

        for idx, u in enumerate(users):
            bg   = CLR["bg"] if idx % 2 == 0 else CLR["bg_card"]
            row  = ctk.CTkFrame(tbl, fg_color=bg, corner_radius=0)
            row.pack(fill="x", padx=8, pady=1)
            vals = [
                str(u.get("UserID", "")),
                u.get("Name", "")[:16],
                u.get("Email", "")[:22],
                u.get("Phone", ""),
                u.get("Role", ""),
                str(u.get("VehicleCount", 0)),
                "⭐" if u.get("IsVIP") else "—",
                u.get("CreatedAt", "")[:10],
            ]
            for i, v in enumerate(vals):
                row.grid_columnconfigure(i, weight=1)
                ctk.CTkLabel(row, text=v, font=FONT["tiny"],
                             text_color=CLR["text"]).grid(row=0, column=i,
                                                           padx=6, pady=5, sticky="w")
            uid = u.get("UserID")
            act = ctk.CTkFrame(row, fg_color="transparent")
            act.grid(row=0, column=len(cols) - 1, padx=4)
            ctk.CTkButton(act, text="VIP Toggle", height=24, width=78,
                          corner_radius=6,
                          fg_color=CLR["accent"], font=FONT["tiny"],
                          command=lambda u_id=uid: self._vip(u_id),
                          ).pack(side="left", padx=2)
            if u.get("Role") != "admin":
                ctk.CTkButton(act, text="Delete", height=24, width=54,
                              corner_radius=6,
                              fg_color=CLR["error"], font=FONT["tiny"],
                              command=lambda u_id=uid: self._delete(u_id),
                              ).pack(side="left", padx=2)

    def _vip(self, uid: int) -> None:
        ok, msg = adm.toggle_vip(uid)
        self.msg.configure(text=msg,
                           text_color=CLR["success"] if ok else CLR["error"])
        self.after(600, self._build)

    def _delete(self, uid: int) -> None:
        ok, msg = adm.delete_user(uid)
        self.msg.configure(text=msg,
                           text_color=CLR["success"] if ok else CLR["error"])
        self.after(600, self._build)


# ---------------------------------------------------------------------------
# Admin Bookings Panel
# ---------------------------------------------------------------------------
class AdminBookingsPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=CLR["bg"])
        self._build()

    def _build(self) -> None:
        for w in self.winfo_children():
            w.destroy()
        ctk.CTkLabel(self, text="📅  Booking Management",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        fil = ctk.CTkFrame(self, fg_color="transparent")
        fil.pack(fill="x", padx=20, pady=8)
        self.status_var = ctk.StringVar(value="All")
        ctk.CTkLabel(fil, text="Filter:", font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="left", padx=(0, 8))
        for s in ["All", "Active", "Waiting", "Completed", "Cancelled", "Pending"]:
            ctk.CTkButton(fil, text=s, height=30, corner_radius=12, width=82,
                          fg_color=status_color(s) if s != "All" else CLR["secondary"],
                          hover_color=CLR["border"], font=FONT["tiny"],
                          command=lambda st=s: self._filter(st),
                          ).pack(side="left", padx=3)

        self.msg = ctk.CTkLabel(fil, text="", font=FONT["tiny"],
                                text_color=CLR["success"])
        self.msg.pack(side="left", padx=8)

        self._render_bookings(adm.get_all_bookings())

    def _filter(self, status: str) -> None:
        bookings = adm.get_all_bookings(None if status == "All" else status)
        self._render_bookings(bookings)

    def _render_bookings(self, bookings) -> None:
        for w in self.winfo_children()[2:]:
            w.destroy()

        tbl = ctk.CTkFrame(self, fg_color=CLR["bg_card"],
                           corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        tbl.pack(fill="x", padx=20, pady=(0, 20))

        cols = ["ID", "User", "Station", "Vehicle", "Charger",
                "Status", "Date", "Cost", "Actions"]
        hdr = ctk.CTkFrame(tbl, fg_color=CLR["primary"], corner_radius=8)
        hdr.pack(fill="x", padx=8, pady=(8, 4))
        for i, h in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr, text=h, font=FONT["tiny"],
                         text_color="white").grid(row=0, column=i,
                                                   padx=6, pady=6, sticky="w")

        for idx, b in enumerate(bookings[:50]):
            bg  = CLR["bg"] if idx % 2 == 0 else CLR["bg_card"]
            row = ctk.CTkFrame(tbl, fg_color=bg, corner_radius=0)
            row.pack(fill="x", padx=8, pady=1)
            vals = [
                f"#{b.get('BookingID','')}",
                b.get("UserName", "")[:14],
                b.get("StationName", "")[:16],
                b.get("VehicleNumber", ""),
                b.get("ChargerType", ""),
                b.get("Status", ""),
                b.get("BookingTime", "")[:10],
                f"₹{b.get('EstimatedCost', 0):.0f}",
            ]
            for i, v in enumerate(vals):
                row.grid_columnconfigure(i, weight=1)
                color = status_color(v) if v in (
                    "Active","Waiting","Completed","Cancelled","Pending") else CLR["text"]
                ctk.CTkLabel(row, text=v, font=FONT["tiny"],
                             text_color=color).grid(row=0, column=i,
                                                     padx=6, pady=5, sticky="w")
            bid    = b.get("BookingID")
            status = b.get("Status")
            act    = ctk.CTkFrame(row, fg_color="transparent")
            act.grid(row=0, column=len(cols) - 1, padx=4)
            if status == "Active":
                ctk.CTkButton(act, text="Complete", height=24, width=70,
                              corner_radius=6, fg_color=CLR["success"],
                              font=FONT["tiny"],
                              command=lambda b_id=bid: self._complete(b_id),
                              ).pack(side="left", padx=2)
            if status not in ("Completed", "Cancelled"):
                ctk.CTkButton(act, text="Cancel", height=24, width=60,
                              corner_radius=6, fg_color=CLR["error"],
                              font=FONT["tiny"],
                              command=lambda b_id=bid: self._cancel(b_id),
                              ).pack(side="left", padx=2)

    def _complete(self, bid: int) -> None:
        ok, msg = adm.force_complete_booking(bid)
        self.msg.configure(text=msg,
                           text_color=CLR["success"] if ok else CLR["error"])
        self.after(600, self._build)

    def _cancel(self, bid: int) -> None:
        ok, msg = adm.force_cancel_booking(bid)
        self.msg.configure(text=msg,
                           text_color=CLR["success"] if ok else CLR["error"])
        self.after(600, self._build)


# ---------------------------------------------------------------------------
# Revenue Panel
# ---------------------------------------------------------------------------
class AdminRevenuePanel(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=CLR["bg"])
        self._build()

    def _build(self) -> None:
        ctk.CTkLabel(self, text="💰  Revenue Analytics",
                     font=FONT["h2"],
                     text_color=CLR["text"]).pack(padx=24, pady=(20, 4), anchor="w")

        # Period selector
        prd = ctk.CTkFrame(self, fg_color="transparent")
        prd.pack(fill="x", padx=20, pady=8)
        self.period_var = ctk.StringVar(value="monthly")
        for p in ["daily", "weekly", "monthly"]:
            ctk.CTkButton(prd, text=p.capitalize(), height=34, corner_radius=10, width=100,
                          fg_color=CLR["primary"] if p == "monthly" else CLR["bg_card"],
                          text_color=CLR["text_white"] if p == "monthly" else CLR["text"],
                          border_width=1, border_color=CLR["border"],
                          font=FONT["small"],
                          command=lambda pv=p: self._load_period(pv),
                          ).pack(side="left", padx=4)

        import payment as pay_mod
        self.export_msg = ctk.CTkLabel(prd, text="", font=FONT["tiny"],
                                       text_color=CLR["success"])
        self.export_msg.pack(side="left", padx=8)
        ctk.CTkButton(prd, text="📄 Export PDF", height=34, corner_radius=10,
                      fg_color=CLR["secondary"],
                      font=FONT["small"],
                      command=lambda: self._export_pdf(pay_mod),
                      ).pack(side="right", padx=4)

        # Revenue chart
        chart_wrap = ctk.CTkFrame(self, fg_color=CLR["bg_card"],
                                  corner_radius=14,
                                  border_width=1, border_color=CLR["border"])
        chart_wrap.pack(fill="x", padx=20, pady=8)
        try:
            embed_chart(chart_wrap, analytics.chart_revenue_trend(6),
                        row=0, col=0, padx=14, pady=14)
        except Exception:
            pass

        self._table_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._table_frame.pack(fill="x", padx=20, pady=(4, 20))
        self._load_period("monthly")

    def _load_period(self, period: str) -> None:
        for w in self._table_frame.winfo_children():
            w.destroy()
        rows = adm.generate_revenue_report_data(period)
        tbl  = ctk.CTkFrame(self._table_frame, fg_color=CLR["bg_card"],
                            corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        tbl.pack(fill="x")
        cols = ["Period", "Transactions", "Revenue (₹)", "Avg Amount (₹)"]
        hdr  = ctk.CTkFrame(tbl, fg_color=CLR["primary"], corner_radius=8)
        hdr.pack(fill="x", padx=8, pady=(8, 4))
        for i, h in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr, text=h, font=FONT["small"],
                         text_color="white").grid(row=0, column=i,
                                                   padx=10, pady=8, sticky="w")
        for idx, r in enumerate(rows):
            bg  = CLR["bg"] if idx % 2 == 0 else CLR["bg_card"]
            row = ctk.CTkFrame(tbl, fg_color=bg, corner_radius=0)
            row.pack(fill="x", padx=8, pady=1)
            vals = [
                r.get("Period", ""),
                str(r.get("Transactions", 0)),
                f"₹{r.get('Revenue', 0):.2f}",
                f"₹{r.get('AvgAmount', 0):.2f}",
            ]
            for i, v in enumerate(vals):
                row.grid_columnconfigure(i, weight=1)
                ctk.CTkLabel(row, text=v, font=FONT["small"],
                             text_color=CLR["text"]).grid(row=0, column=i,
                                                           padx=10, pady=8, sticky="w")

    def _export_pdf(self, pay_mod) -> None:
        ok, path = pay_mod.export_revenue_report(self.period_var.get())
        msg = f"✅ Saved: {os.path.basename(path)}" if ok else f"⚠  {path}"
        self.export_msg.configure(text=msg,
                                   text_color=CLR["success"] if ok else CLR["error"])
        if ok:
            try:
                os.startfile(path)
            except Exception:
                pass
