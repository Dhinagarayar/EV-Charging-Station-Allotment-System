"""
ui/stations.py - Charging Stations Browser
EV Charging Station Allotment System
Search, filter, sort station cards with Book button.
"""
import customtkinter as ctk
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import station as st

SORT_OPTIONS = ["Distance", "Price", "Availability", "Rating"]


class StationsPage(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate  = navigate_callback
        self._stations = []
        self._build()
        self._load_stations()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Top bar
        top = ctk.CTkFrame(self, fg_color=CLR["bg_card"],
                           corner_radius=0, height=64,
                           border_width=0)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(1, weight=1)
        top.grid_propagate(False)

        ctk.CTkLabel(top, text="⚡  Charging Stations",
                     font=FONT["h3"],
                     text_color=CLR["text"]).grid(row=0, column=0,
                                                   padx=20, pady=16)

        # Search bar
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._apply_filters())
        ctk.CTkEntry(top, textvariable=self.search_var,
                     placeholder_text="🔍  Search by name or address...",
                     height=38, corner_radius=20,
                     border_color=CLR["border"],
                     font=FONT["body"]).grid(row=0, column=1, padx=20,
                                             pady=14, sticky="ew")

        # Sort dropdown
        self.sort_var = ctk.StringVar(value="Distance")
        ctk.CTkOptionMenu(top, values=SORT_OPTIONS,
                          variable=self.sort_var,
                          height=38, corner_radius=10,
                          fg_color=CLR["primary"],
                          button_color=CLR["primary_dark"],
                          font=FONT["small"],
                          command=lambda _: self._apply_filters(),
                          ).grid(row=0, column=2, padx=(0, 12), pady=14)

        # Filter bar
        fil = ctk.CTkFrame(self, fg_color=CLR["bg"],
                           corner_radius=0, height=52)
        fil.grid(row=1, column=0, sticky="ew")
        fil.grid_propagate(False)

        self.fast_var   = ctk.BooleanVar()
        self.slow_var   = ctk.BooleanVar()
        self.avail_var  = ctk.BooleanVar(value=True)

        ctk.CTkLabel(fil, text="Filters:",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="left", padx=16)
        for text, var in [("⚡ Fast Charger", self.fast_var),
                          ("🐢 Slow Charger", self.slow_var),
                          ("✅ Available Only", self.avail_var)]:
            ctk.CTkCheckBox(fil, text=text, variable=var,
                            font=FONT["small"],
                            text_color=CLR["text"],
                            fg_color=CLR["primary"],
                            checkmark_color="white",
                            command=self._apply_filters).pack(side="left", padx=10)

        self.count_label = ctk.CTkLabel(fil, text="",
                                        font=FONT["small"],
                                        text_color=CLR["text_muted"])
        self.count_label.pack(side="right", padx=16)

        # Scrollable station grid
        self.scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"])
        self.scroll.grid(row=2, column=0, sticky="nsew")
        self.grid_rowconfigure(2, weight=1)
        self.scroll.grid_columnconfigure((0, 1), weight=1)

    # ------------------------------------------------------------------
    def _load_stations(self) -> None:
        self._stations = st.get_all_stations(active_only=True)
        self._apply_filters()

    def _apply_filters(self) -> None:
        query   = self.search_var.get().strip().lower()
        results = self._stations

        if query:
            results = [s for s in results
                       if query in s["StationName"].lower()
                       or query in s["Address"].lower()]

        results = st.filter_stations(
            results,
            fast_only      = self.fast_var.get(),
            slow_only      = self.slow_var.get(),
            available_only = self.avail_var.get(),
        )
        results = st.sort_stations(results, self.sort_var.get())
        self._render(results)

    def _render(self, stations) -> None:
        for w in self.scroll.winfo_children():
            w.destroy()
        self.count_label.configure(text=f"{len(stations)} stations found")

        if not stations:
            ctk.CTkLabel(self.scroll,
                         text="😕  No stations match your filters.",
                         font=FONT["h4"],
                         text_color=CLR["text_muted"]).grid(
                             row=0, column=0, columnspan=2, pady=40)
            return

        for idx, s in enumerate(stations):
            self._station_card(s, idx // 2, idx % 2)

    def _station_card(self, s: dict, row: int, col: int) -> None:
        avail   = s.get("ChargersAvailable", 0)
        total   = s.get("TotalChargers", 1)
        pct     = avail / total if total else 0
        clr_bar = CLR["success"] if pct > 0.5 else CLR["warning"] if pct > 0 else CLR["error"]

        card = ctk.CTkFrame(self.scroll, fg_color=CLR["bg_card"],
                            corner_radius=16,
                            border_width=1, border_color=CLR["border"])
        card.grid(row=row, column=col, padx=12, pady=10, sticky="ew")

        # Header
        hdr = ctk.CTkFrame(card, fg_color=CLR["sidebar"], corner_radius=12, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(hdr, text=f"⚡  {s['StationName']}",
                     font=FONT["h4"],
                     text_color=CLR["text_white"]).pack(side="left", padx=14, pady=12)

        rating_text = f"{'⭐' * int(s['Rating'])}  {s['Rating']}"
        ctk.CTkLabel(hdr, text=rating_text,
                     font=FONT["tiny"],
                     text_color=CLR["accent"]).pack(side="right", padx=14)

        # Body
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(padx=14, pady=10, fill="x")

        ctk.CTkLabel(body, text=f"📍 {s['Address']}",
                     font=FONT["small"],
                     text_color=CLR["text_muted"],
                     wraplength=300, justify="left").pack(anchor="w")

        # Stats row
        stats = ctk.CTkFrame(body, fg_color="transparent")
        stats.pack(fill="x", pady=8)
        for icon, val in [("📏", f"{s['Distance']} km"),
                          ("💰", f"₹{s['PricePerkWh']}/kWh"),
                          ("⚡", f"{s.get('FastChargers',0)} Fast"),
                          ("🐢", f"{s.get('SlowChargers',0)} Slow")]:
            chip = ctk.CTkFrame(stats, fg_color=CLR["bg"],
                                corner_radius=8)
            chip.pack(side="left", padx=4)
            ctk.CTkLabel(chip, text=f"{icon} {val}",
                         font=FONT["tiny"],
                         text_color=CLR["text"]).pack(padx=8, pady=4)

        # Availability bar
        av_row = ctk.CTkFrame(body, fg_color="transparent")
        av_row.pack(fill="x", pady=4)
        ctk.CTkLabel(av_row, text=f"Slots: {avail}/{total}",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(side="left")
        bar = ctk.CTkProgressBar(av_row, height=8, corner_radius=4,
                                 progress_color=clr_bar,
                                 fg_color=CLR["border"], width=120)
        bar.set(pct)
        bar.pack(side="right")

        # Availability badge
        badge_text = "Available" if avail > 0 else "Full"
        badge_col  = CLR["success"] if avail > 0 else CLR["error"]
        ctk.CTkLabel(body, text=badge_text,
                     fg_color=badge_col, corner_radius=8,
                     font=FONT["tiny"], text_color="white").pack(anchor="w", pady=4)

        # View Details button
        ctk.CTkButton(
            card,
            text="ℹ  View Details",
            height=36, corner_radius=10,
            fg_color=CLR["secondary"],
            hover_color=CLR["secondary_dk"],
            font=FONT["small"],
            command=lambda sid=s["StationID"]: self.navigate("station_detail",
                                                              station_id=sid),
        ).pack(fill="x", padx=14, pady=(4, 0))

        # Book button
        ctk.CTkButton(
            card,
            text="Book Slot →" if avail > 0 else "Join Waiting Queue",
            height=40, corner_radius=10,
            fg_color=CLR["primary"] if avail > 0 else CLR["warning"],
            hover_color=CLR["primary_dark"] if avail > 0 else CLR["accent_dark"],
            font=FONT["h4"],
            state="normal",
            command=lambda sid=s["StationID"]: self.navigate("book_slot",
                                                              station_id=sid),
        ).pack(fill="x", padx=14, pady=(4, 14))
