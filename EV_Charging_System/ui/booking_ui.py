"""
ui/booking_ui.py - Slot Booking Page
EV Charging Station Allotment System
Select date, time slot, charger type, enter battery %, see estimations, confirm booking.
"""
import customtkinter as ctk
import sys, os
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import auth, database as db, booking as bk, station as st

HOUR_SLOTS = [f"{h:02d}:00" for h in range(6, 23)]   # 06:00 – 22:00


class BookingPage(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback, station_id=None):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate    = navigate_callback
        self.station_id  = station_id
        self._sel_date   = date.today().isoformat()
        self._sel_time   = None
        self._date_btns  = {}
        self._slot_btns  = {}
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=CLR["sidebar"],
                           corner_radius=0, height=64)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        ctk.CTkButton(hdr, text="← Back",
                      fg_color="transparent",
                      hover_color=CLR["sidebar_hover"],
                      text_color=CLR["text_white"],
                      font=FONT["body"], width=80,
                      command=lambda: self.navigate("stations"),
                      ).pack(side="left", padx=16, pady=14)
        ctk.CTkLabel(hdr, text="📅  Book a Charging Slot",
                     font=FONT["h3"],
                     text_color=CLR["text_white"]).pack(side="left", padx=8)

        # Scrollable content
        scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"])
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0, 1), weight=1)
        self._scroll = scroll

        station  = st.get_station(self.station_id) if self.station_id else None
        user     = auth.get_current_user() or {}
        uid      = user.get("UserID")
        vehicles = db.get_vehicles_by_user(uid) if uid else []

        # Station info card
        if station:
            info = ctk.CTkFrame(scroll, fg_color=CLR["sidebar"],
                                corner_radius=14)
            info.grid(row=0, column=0, columnspan=2,
                      padx=20, pady=(20, 10), sticky="ew")
            ctk.CTkLabel(info,
                         text=f"⚡  {station['StationName']}",
                         font=FONT["h3"],
                         text_color=CLR["text_white"]).pack(padx=20, pady=(16, 4),
                                                             anchor="w")
            ctk.CTkLabel(info,
                         text=f"📍 {station['Address']}  |  "
                              f"💰 ₹{station['PricePerkWh']}/kWh  |  "
                              f"🔌 {station['ChargersAvailable']}/{station['TotalChargers']} available  |  "
                              f"⭐ {station['Rating']}",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(padx=20, pady=(0, 16),
                                                              anchor="w")

        # ── Date Picker row ──────────────────────────────────────────
        date_card = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=CLR["border"])
        date_card.grid(row=1, column=0, columnspan=2,
                       padx=20, pady=(4, 6), sticky="ew")
        ctk.CTkLabel(date_card, text="Select Date",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", padx=20, pady=(14, 6))
        date_row = ctk.CTkFrame(date_card, fg_color="transparent")
        date_row.pack(fill="x", padx=16, pady=(0, 14))
        today = date.today()
        for i in range(7):
            d = today + timedelta(days=i)
            d_str = d.isoformat()
            label = d.strftime("%a\n%d %b")
            btn = ctk.CTkButton(
                date_row,
                text=label,
                width=78, height=52,
                corner_radius=10,
                font=FONT["small"],
                fg_color=CLR["primary"] if d_str == self._sel_date else CLR["bg"],
                hover_color=CLR["primary_dark"],
                text_color=CLR["text_white"] if d_str == self._sel_date else CLR["text"],
                border_width=1,
                border_color=CLR["primary"] if d_str == self._sel_date else CLR["border"],
                command=lambda ds=d_str: self._select_date(ds),
            )
            btn.pack(side="left", padx=4)
            self._date_btns[d_str] = btn

        # ── Time Slot Grid ──────────────────────────────────────────
        slot_card = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=CLR["border"])
        slot_card.grid(row=2, column=0, columnspan=2,
                       padx=20, pady=(0, 6), sticky="ew")
        slot_hdr = ctk.CTkFrame(slot_card, fg_color="transparent")
        slot_hdr.pack(fill="x", padx=20, pady=(14, 8))
        ctk.CTkLabel(slot_hdr, text="Select Time Slot",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(side="left")
        # Legend
        for clr, lbl in [(CLR["success"], "Available"),
                          (CLR["error"], "Booked"),
                          (CLR["secondary"], "Selected")]:
            dot = ctk.CTkFrame(slot_hdr, fg_color=clr,
                               width=12, height=12, corner_radius=6)
            dot.pack(side="right", padx=(0, 2))
            ctk.CTkLabel(slot_hdr, text=lbl,
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack(side="right", padx=(0, 8))

        self._slot_frame = ctk.CTkFrame(slot_card, fg_color="transparent")
        self._slot_frame.pack(fill="x", padx=16, pady=(0, 14))

        # Left column – booking form
        form = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                            corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        form.grid(row=3, column=0, padx=(20, 8), pady=10, sticky="nsew")
        inner = ctk.CTkFrame(form, fg_color="transparent")
        inner.pack(padx=20, pady=20, fill="both", expand=True)

        ctk.CTkLabel(inner, text="Booking Details",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 14))

        # Vehicle selector
        ctk.CTkLabel(inner, text="Select Vehicle *",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        veh_labels = [f"{v['VehicleNumber']} ({v['VehicleType']})" for v in vehicles]
        self.veh_var = ctk.StringVar(value=veh_labels[0] if veh_labels else "No vehicles")
        ctk.CTkOptionMenu(inner, values=veh_labels if veh_labels else ["—"],
                          variable=self.veh_var,
                          height=40, corner_radius=10,
                          fg_color=CLR["border"],
                          button_color=CLR["primary"],
                          text_color=CLR["text"],
                          font=FONT["body"],
                          command=lambda _: self._update_estimate(),
                          ).pack(fill="x", pady=(4, 12))

        # Charger type
        ctk.CTkLabel(inner, text="Charger Type *",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        self.charger_var = ctk.StringVar(value="Slow")
        ctype_row = ctk.CTkFrame(inner, fg_color="transparent")
        ctype_row.pack(fill="x", pady=(4, 12))
        for ctype in ["Slow", "Fast"]:
            ctk.CTkRadioButton(ctype_row, text=ctype,
                               variable=self.charger_var,
                               value=ctype,
                               font=FONT["body"],
                               text_color=CLR["text"],
                               fg_color=CLR["primary"],
                               command=self._on_charger_change,
                               ).pack(side="left", padx=12)

        # Battery % slider
        ctk.CTkLabel(inner, text="Current Battery %",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w")
        batt_row = ctk.CTkFrame(inner, fg_color="transparent")
        batt_row.pack(fill="x", pady=(4, 4))
        self.batt_var = ctk.DoubleVar(value=30)
        self.batt_label = ctk.CTkLabel(batt_row, text="30%",
                                       font=FONT["h4"],
                                       text_color=CLR["primary"])
        self.batt_label.pack(side="right")
        ctk.CTkSlider(batt_row, from_=0, to=99,
                      number_of_steps=99,
                      variable=self.batt_var,
                      button_color=CLR["primary"],
                      progress_color=CLR["primary"],
                      command=self._on_batt_slide).pack(side="left",
                                                         fill="x", expand=True)

        # Target % slider
        ctk.CTkLabel(inner, text="Target Battery %",
                     font=FONT["small"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(8, 0))
        tgt_row = ctk.CTkFrame(inner, fg_color="transparent")
        tgt_row.pack(fill="x", pady=(4, 12))
        self.tgt_var   = ctk.DoubleVar(value=100)
        self.tgt_label = ctk.CTkLabel(tgt_row, text="100%",
                                      font=FONT["h4"],
                                      text_color=CLR["secondary"])
        self.tgt_label.pack(side="right")
        ctk.CTkSlider(tgt_row, from_=1, to=100,
                      number_of_steps=99,
                      variable=self.tgt_var,
                      button_color=CLR["secondary"],
                      progress_color=CLR["secondary"],
                      command=self._on_tgt_slide).pack(side="left",
                                                        fill="x", expand=True)

        # Emergency flag
        self.emerg_var = ctk.BooleanVar()
        ctk.CTkCheckBox(inner, text="🚨 Emergency Vehicle",
                        variable=self.emerg_var,
                        font=FONT["small"],
                        text_color=CLR["error"],
                        fg_color=CLR["error"],
                        checkmark_color="white").pack(anchor="w", pady=4)

        # Right column – estimation panel
        est = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                           corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        est.grid(row=3, column=1, padx=(8, 20), pady=10, sticky="nsew")
        self._est_inner = ctk.CTkFrame(est, fg_color="transparent")
        self._est_inner.pack(padx=20, pady=20, fill="both", expand=True)

        ctk.CTkLabel(self._est_inner, text="📊  Estimation",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 14))

        self.est_time_lbl  = self._est_row("⏱  Charging Time",  "—")
        self.est_cost_lbl  = self._est_row("💰  Estimated Cost", "—")
        self.est_enrg_lbl  = self._est_row("⚡  Energy Needed",  "—")
        self.est_wait_lbl  = self._est_row("⏳  Est. Wait Time", "—")
        self.est_prio_lbl  = self._est_row("🎯  Priority Level", "—")
        self.est_slot_lbl  = self._est_row("🕐  Time Slot",      "Not selected")

        # Message label
        self.msg_label = ctk.CTkLabel(scroll, text="",
                                      font=FONT["small"],
                                      text_color=CLR["error"])
        self.msg_label.grid(row=4, column=0, columnspan=2,
                            padx=20, pady=(4, 0))

        # Confirm button
        self.book_btn = ctk.CTkButton(
            scroll,
            text="Confirm Booking  →",
            height=50, corner_radius=14,
            fg_color=CLR["primary"],
            hover_color=CLR["primary_dark"],
            font=("Segoe UI", 15, "bold"),
            command=self._confirm_booking,
        )
        self.book_btn.grid(row=5, column=0, columnspan=2,
                           padx=20, pady=(8, 24), sticky="ew")

        self._vehicles = vehicles
        self._station  = station
        self._refresh_slots()
        self._update_estimate()

    # ------------------------------------------------------------------
    def _est_row(self, label: str, value: str) -> ctk.CTkLabel:
        row = ctk.CTkFrame(self._est_inner, fg_color=CLR["bg"],
                           corner_radius=8)
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text=label, font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="left", padx=12, pady=10)
        lbl = ctk.CTkLabel(row, text=value, font=FONT["h4"],
                           text_color=CLR["text"])
        lbl.pack(side="right", padx=12)
        return lbl

    # ------------------------------------------------------------------
    def _select_date(self, d_str: str) -> None:
        old = self._sel_date
        self._sel_date = d_str
        self._sel_time = None
        # Update date button styles
        for ds, btn in self._date_btns.items():
            if ds == d_str:
                btn.configure(fg_color=CLR["primary"],
                              text_color=CLR["text_white"],
                              border_color=CLR["primary"])
            else:
                btn.configure(fg_color=CLR["bg"],
                              text_color=CLR["text"],
                              border_color=CLR["border"])
        self._refresh_slots()
        self._update_estimate()

    def _on_charger_change(self) -> None:
        self._refresh_slots()
        self._update_estimate()

    def _refresh_slots(self) -> None:
        """Redraw the time slot grid for current date + charger type."""
        for w in self._slot_frame.winfo_children():
            w.destroy()
        self._slot_btns.clear()

        booked = set()
        if self._station and self._sel_date:
            try:
                booked = set(bk.get_booked_time_slots(
                    self._station["StationID"],
                    self._sel_date,
                    self.charger_var.get()
                ))
            except Exception:
                pass

        cols = 6
        for idx, slot in enumerate(HOUR_SLOTS):
            r, c = divmod(idx, cols)
            is_booked = slot in booked
            is_sel    = slot == self._sel_time
            if is_sel:
                fg  = CLR["secondary"]
                tfg = CLR["text_white"]
            elif is_booked:
                fg  = CLR["error"]
                tfg = CLR["text_white"]
            else:
                fg  = CLR["success"]
                tfg = CLR["text_white"]
            btn = ctk.CTkButton(
                self._slot_frame,
                text=slot,
                width=80, height=36,
                corner_radius=8,
                font=FONT["small"],
                fg_color=fg,
                hover_color=CLR["secondary_dk"] if not is_booked else CLR["error"],
                text_color=tfg,
                state="disabled" if is_booked else "normal",
                command=(lambda s=slot: self._select_slot(s)) if not is_booked else None,
            )
            btn.grid(row=r, column=c, padx=4, pady=4)
            self._slot_btns[slot] = btn

    def _select_slot(self, slot: str) -> None:
        old = self._sel_time
        self._sel_time = slot
        # Update old slot button back to green
        if old and old in self._slot_btns:
            self._slot_btns[old].configure(
                fg_color=CLR["success"], text_color=CLR["text_white"])
        # Highlight new selection
        if slot in self._slot_btns:
            self._slot_btns[slot].configure(
                fg_color=CLR["secondary"], text_color=CLR["text_white"])
        self._update_estimate()

    # ------------------------------------------------------------------
    def _on_batt_slide(self, val) -> None:
        self.batt_label.configure(text=f"{int(val)}%")
        self._update_estimate()

    def _on_tgt_slide(self, val) -> None:
        self.tgt_label.configure(text=f"{int(val)}%")
        self._update_estimate()

    def _get_selected_vehicle(self):
        label = self.veh_var.get()
        for v in self._vehicles:
            if v["VehicleNumber"] in label:
                return v
        return None

    def _update_estimate(self) -> None:
        vehicle  = self._get_selected_vehicle()
        station  = self._station
        if not vehicle or not station:
            return
        batt   = float(self.batt_var.get())
        target = float(self.tgt_var.get())
        ctype  = self.charger_var.get()

        if target <= batt:
            target = min(batt + 10, 100)
            self.tgt_var.set(target)
            self.tgt_label.configure(text=f"{int(target)}%")

        time_hrs = bk.estimate_charging_time(
            vehicle["BatteryCapacity"], batt, target, ctype)
        energy, base, total = bk.estimate_cost(
            vehicle["BatteryCapacity"], batt, target, station["PricePerkWh"])
        wait = bk.estimate_waiting_time(station["StationID"])

        user   = auth.get_current_user() or {}
        is_vip = bool(user.get("IsVIP", 0))
        prio   = bk.get_booking_priority(batt, self.emerg_var.get(), is_vip)
        prio_labels = {0: "🚨 Emergency", 1: "🔴 High (Low Battery)",
                       2: "⭐ VIP", 3: "🟢 Normal"}

        self.est_time_lbl.configure(text=f"{time_hrs:.2f} hrs")
        self.est_cost_lbl.configure(text=f"₹{total:.2f}")
        self.est_enrg_lbl.configure(text=f"{energy:.2f} kWh")
        self.est_wait_lbl.configure(text=f"{wait:.1f} hrs" if wait > 0 else "None")
        self.est_prio_lbl.configure(text=prio_labels.get(prio, "Normal"))
        slot_display = f"{self._sel_date}  {self._sel_time}" if self._sel_time else "Not selected"
        self.est_slot_lbl.configure(text=slot_display)

    # ------------------------------------------------------------------
    def _confirm_booking(self) -> None:
        user    = auth.get_current_user()
        vehicle = self._get_selected_vehicle()
        if not user or not vehicle or not self._station:
            self.msg_label.configure(text="⚠  Missing booking details.",
                                     text_color=CLR["error"])
            return

        batt   = float(self.batt_var.get())
        target = float(self.tgt_var.get())
        if target <= batt:
            self.msg_label.configure(text="⚠  Target must be higher than current battery.",
                                     text_color=CLR["error"])
            return

        self.book_btn.configure(state="disabled", text="Processing…")
        self.msg_label.configure(text="")

        ok, msg, booking = bk.book_slot(
            user_id       = user["UserID"],
            station_id    = self._station["StationID"],
            vehicle_id    = vehicle["VehicleID"],
            charger_type  = self.charger_var.get(),
            battery_before= batt,
            target_pct    = target,
            is_emergency  = self.emerg_var.get(),
            slot_date     = self._sel_date,
            slot_time     = self._sel_time,
        )
        self.book_btn.configure(state="normal", text="Confirm Booking  →")

        color = CLR["success"] if ok else CLR["error"]
        self.msg_label.configure(text=f"{'✅' if ok else '⚠'}  {msg}",
                                 text_color=color)
        if ok and booking:
            if booking.get("Status") == "Active":
                self.after(1200, lambda: self.navigate("charging",
                                                        booking_id=booking["BookingID"]))
            else:
                self.after(1200, lambda: self.navigate("bookings"))
