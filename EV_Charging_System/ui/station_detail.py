"""
ui/station_detail.py - Station Detail Page
EV Charging Station Allotment System
Shows full station info on the left and an embedded Google Maps view on the right.
"""
import customtkinter as ctk
import webbrowser
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import station as st

# Try to import tkinterweb for embedded map; fall back gracefully
try:
    from tkinterweb import HtmlFrame
    _TKWEB_OK = True
except Exception:
    _TKWEB_OK = False


def _star_string(rating: float) -> str:
    full  = int(rating)
    half  = 1 if (rating - full) >= 0.5 else 0
    empty = 5 - full - half
    return "★" * full + "½" * half + "☆" * empty


class StationDetailPage(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback, station_id=None):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate   = navigate_callback
        self.station_id = station_id
        self._station   = st.get_station(station_id) if station_id else None
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header bar ──────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=CLR["sidebar"],
                           corner_radius=0, height=64)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)

        ctk.CTkButton(
            hdr, text="← Back",
            fg_color="transparent",
            hover_color=CLR["sidebar_hover"],
            text_color=CLR["text_white"],
            font=FONT["body"], width=80,
            command=lambda: self.navigate("stations"),
        ).pack(side="left", padx=16, pady=14)

        name = self._station["StationName"] if self._station else "Station Detail"
        ctk.CTkLabel(
            hdr, text=f"⚡  {name}",
            font=FONT["h3"],
            text_color=CLR["text_white"],
        ).pack(side="left", padx=8)

        # ── Two-column body ─────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color=CLR["bg"], corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=360)
        body.grid_columnconfigure(1, weight=1)

        self._build_info_panel(body)
        self._build_map_panel(body)

    # ------------------------------------------------------------------
    def _build_info_panel(self, parent) -> None:
        """Left panel: station details + nearby stations + Book Now CTA."""
        scroll = ctk.CTkScrollableFrame(parent, fg_color=CLR["bg"],
                                        width=360)
        scroll.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)

        s = self._station
        if not s:
            ctk.CTkLabel(scroll, text="Station not found.",
                         font=FONT["body"],
                         text_color=CLR["text_muted"]).pack(pady=40)
            return

        # ── Station name + rating ───────────────────────────────────
        name_card = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=CLR["border"])
        name_card.pack(fill="x", pady=(0, 10))

        hdr2 = ctk.CTkFrame(name_card, fg_color=CLR["sidebar"],
                             corner_radius=12, height=60)
        hdr2.pack(fill="x")
        hdr2.pack_propagate(False)
        ctk.CTkLabel(hdr2, text=f"⚡  {s['StationName']}",
                     font=FONT["h4"],
                     text_color=CLR["text_white"]).pack(side="left",
                                                         padx=16, pady=12)

        inner = ctk.CTkFrame(name_card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)

        # Address
        ctk.CTkLabel(inner, text=f"📍  {s['Address']}",
                     font=FONT["body"],
                     text_color=CLR["text"],
                     wraplength=300, justify="left").pack(anchor="w", pady=(0, 6))

        # Rating stars
        stars = _star_string(s["Rating"])
        ctk.CTkLabel(inner, text=f"{stars}  {s['Rating']} / 5",
                     font=FONT["h4"],
                     text_color=CLR["accent"]).pack(anchor="w", pady=(0, 8))

        # ── Stats grid ──────────────────────────────────────────────
        stats_frame = ctk.CTkFrame(inner, fg_color="transparent")
        stats_frame.pack(fill="x", pady=4)
        stats_frame.grid_columnconfigure((0, 1), weight=1)

        def stat_chip(parent, icon, label, val, row, col):
            chip = ctk.CTkFrame(parent, fg_color=CLR["bg"],
                                corner_radius=10)
            chip.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
            ctk.CTkLabel(chip, text=f"{icon}  {label}",
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack(anchor="w",
                                                             padx=10, pady=(8, 0))
            ctk.CTkLabel(chip, text=str(val),
                         font=FONT["h4"],
                         text_color=CLR["text"]).pack(anchor="w",
                                                       padx=10, pady=(2, 8))

        avail = s.get("ChargersAvailable", 0)
        total = s.get("TotalChargers", 1)
        stat_chip(stats_frame, "⚡", "Fast Chargers",  s.get("FastChargers", 0),  0, 0)
        stat_chip(stats_frame, "🐢", "Slow Chargers",  s.get("SlowChargers", 0),  0, 1)
        stat_chip(stats_frame, "🔌", "Available",      f"{avail}/{total}",          1, 0)
        stat_chip(stats_frame, "💰", "Price/kWh",      f"₹{s['PricePerkWh']}",     1, 1)
        stat_chip(stats_frame, "📏", "Distance",       f"{s['Distance']} km",       2, 0)

        # ── Utilisation bar ─────────────────────────────────────────
        pct = avail / total if total else 0
        clr_bar = (CLR["success"] if pct > 0.5
                   else CLR["warning"] if pct > 0 else CLR["error"])
        util_row = ctk.CTkFrame(inner, fg_color="transparent")
        util_row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(util_row, text="Utilisation",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="left")
        ctk.CTkLabel(util_row, text=f"{int(pct*100)}%",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(side="right")
        bar = ctk.CTkProgressBar(inner, height=10, corner_radius=5,
                                 progress_color=clr_bar,
                                 fg_color=CLR["border"])
        bar.set(pct)
        bar.pack(fill="x", pady=(4, 8))

        # ── Nearby stations ─────────────────────────────────────────
        nearby_card = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                                   corner_radius=14,
                                   border_width=1, border_color=CLR["border"])
        nearby_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(nearby_card, text="📍  Nearby Stations",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", padx=16, pady=(14, 8))
        try:
            all_st = st.get_all_stations(active_only=True)
            nearby = [x for x in all_st
                      if x["StationID"] != s["StationID"]][:4]
        except Exception:
            nearby = []

        if nearby:
            for ns in nearby:
                row_f = ctk.CTkFrame(nearby_card, fg_color=CLR["bg"],
                                     corner_radius=8)
                row_f.pack(fill="x", padx=12, pady=3)
                ctk.CTkLabel(row_f, text=f"⚡ {ns['StationName']}",
                             font=FONT["small"],
                             text_color=CLR["text"]).pack(side="left",
                                                           padx=10, pady=8)
                ctk.CTkLabel(row_f, text=f"{ns['Distance']} km",
                             font=FONT["tiny"],
                             text_color=CLR["text_muted"]).pack(side="right",
                                                                  padx=10)
        else:
            ctk.CTkLabel(nearby_card, text="No nearby stations found.",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(padx=16, pady=(0, 14))
        ctk.CTkFrame(nearby_card, fg_color="transparent", height=8).pack()

        # ── Book Now CTA ────────────────────────────────────────────
        ctk.CTkButton(
            scroll,
            text="⚡  Book Now →",
            height=50, corner_radius=14,
            fg_color=CLR["primary"],
            hover_color=CLR["primary_dark"],
            font=("Segoe UI", 15, "bold"),
            command=lambda: self.navigate("book_slot",
                                          station_id=self.station_id),
        ).pack(fill="x", pady=(4, 16))

    # ------------------------------------------------------------------
    def _build_map_panel(self, parent) -> None:
        """Right panel: embedded Google Maps or fallback canvas."""
        s = self._station

        map_outer = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=CLR["border"])
        map_outer.grid(row=0, column=1, sticky="nsew",
                       padx=(0, 16), pady=16)
        map_outer.grid_rowconfigure(1, weight=1)
        map_outer.grid_columnconfigure(0, weight=1)

        # Top toolbar
        toolbar = ctk.CTkFrame(map_outer, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        ctk.CTkLabel(toolbar, text="🗺  Map",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(side="left")

        lat = s["Latitude"]  if s else 12.9716
        lon = s["Longitude"] if s else 77.5946
        maps_url = f"https://www.google.com/maps?q={lat},{lon}&z=15"
        embed_url = (f"https://maps.google.com/maps?q={lat},{lon}"
                     f"&z=15&output=embed")

        ctk.CTkButton(
            toolbar, text="🔗 Open in Browser",
            width=140, height=34, corner_radius=8,
            fg_color=CLR["secondary"],
            hover_color=CLR["secondary_dk"],
            font=FONT["small"],
            command=lambda: webbrowser.open(maps_url),
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            toolbar, text="🧭 Get Directions",
            width=130, height=34, corner_radius=8,
            fg_color=CLR["primary"],
            hover_color=CLR["primary_dark"],
            font=FONT["small"],
            command=lambda: webbrowser.open(
                f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"),
        ).pack(side="right")

        # Map content area
        map_content = ctk.CTkFrame(map_outer, fg_color=CLR["bg"],
                                   corner_radius=10)
        map_content.grid(row=1, column=0, sticky="nsew",
                         padx=12, pady=(0, 12))
        map_content.grid_rowconfigure(0, weight=1)
        map_content.grid_columnconfigure(0, weight=1)

        if _TKWEB_OK:
            try:
                html_frame = HtmlFrame(map_content, messages_enabled=False)
                html_frame.grid(row=0, column=0, sticky="nsew")
                html_content = (
                    "<!DOCTYPE html><html><head>"
                    "<style>body{margin:0;padding:0;overflow:hidden;}</style></head>"
                    "<body>"
                    f'<iframe src="{embed_url}" '
                    'width="100%" height="100%" style="border:0;" '
                    'allowfullscreen="" loading="lazy" '
                    'referrerpolicy="no-referrer-when-downgrade"></iframe>'
                    "</body></html>"
                )
                html_frame.load_html(html_content)
                return
            except Exception:
                pass

        # Fallback canvas map
        self._draw_fallback_map(map_content, lat, lon, s)

    def _draw_fallback_map(self, parent, lat, lon, s):
        """Simple canvas placeholder with pin and station info."""
        import tkinter as tk

        canvas = tk.Canvas(parent, bg="#e8f4e8",
                           highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")

        def _draw(event=None):
            w = canvas.winfo_width()  or 600
            h = canvas.winfo_height() or 400
            canvas.delete("all")

            # Grid lines
            for i in range(0, w, 40):
                canvas.create_line(i, 0, i, h,
                                   fill="#c8e6c9", width=1)
            for j in range(0, h, 40):
                canvas.create_line(0, j, w, j,
                                   fill="#c8e6c9", width=1)

            # Roads
            cx, cy = w // 2, h // 2
            canvas.create_line(0, cy, w, cy, fill="#a5d6a7", width=6)
            canvas.create_line(cx, 0, cx, h, fill="#a5d6a7", width=6)
            canvas.create_line(0, cy - 60, w, cy - 60,
                               fill="#c8e6c9", width=3)
            canvas.create_line(cx + 80, 0, cx + 80, h,
                               fill="#c8e6c9", width=3)

            # Pin
            r = 18
            canvas.create_oval(cx - r, cy - r*2 - r,
                                cx + r, cy - r*2 + r,
                                fill="#16A34A", outline="white", width=3)
            canvas.create_polygon(cx - r//2, cy - r,
                                  cx + r//2, cy - r,
                                  cx, cy,
                                  fill="#16A34A", outline="white")
            canvas.create_text(cx, cy - r*2,
                               text="⚡", fill="white",
                               font=("Segoe UI Emoji", 12))

            # Label
            sname = s["StationName"] if s else "Station"
            canvas.create_rectangle(cx - 120, cy + 16,
                                     cx + 120, cy + 56,
                                     fill="white", outline="#e5e7eb",
                                     width=2)
            canvas.create_text(cx, cy + 36, text=sname,
                               fill="#111827",
                               font=("Segoe UI", 11, "bold"),
                               width=220)

            # Coords label
            canvas.create_text(10, h - 10,
                               text=f"Lat: {lat:.4f}  Lon: {lon:.4f}",
                               anchor="sw",
                               fill="#6b7280",
                               font=("Segoe UI", 9))

            # Note
            canvas.create_text(w - 10, h - 10,
                               text="Install tkinterweb for live map",
                               anchor="se",
                               fill="#9ca3af",
                               font=("Segoe UI", 9))

        canvas.bind("<Configure>", _draw)
        canvas.after(50, _draw)
