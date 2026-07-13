"""
ui/charging.py - Live Charging Screen
EV Charging Station Allotment System
Circular battery indicator, animated charging cable, live stats.
"""
import customtkinter as ctk
import tkinter as tk
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
from utils.theme import tint as _tint
import auth, booking as bk, database as db


class ChargingScreen(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback, booking_id=None):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate   = navigate_callback
        self.booking_id = booking_id
        self._running   = True
        self._anim_step = 0
        self._build()
        self._start_polling()

    def destroy(self):
        self._running = False
        super().destroy()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=CLR["sidebar"],
                           corner_radius=0, height=64)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        ctk.CTkLabel(hdr, text="⚡  Live Charging Session",
                     font=FONT["h3"],
                     text_color=CLR["text_white"]).pack(side="left", padx=20, pady=16)
        ctk.CTkLabel(hdr, text=f"Booking #{self.booking_id}",
                     font=FONT["small"],
                     text_color=CLR["text_muted"]).pack(side="right", padx=20)

        # Content
        content = ctk.CTkFrame(self, fg_color=CLR["bg"], corner_radius=0)
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        # Left – circular battery
        left = ctk.CTkFrame(content, fg_color=CLR["bg_card"],
                            corner_radius=16,
                            border_width=1, border_color=CLR["border"])
        left.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="nsew")

        ctk.CTkLabel(left, text="Battery Level",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(pady=(20, 4))

        # Canvas for circular indicator (plain tk.Canvas for arc drawing)
        self.arc_canvas = tk.Canvas(left, width=240, height=240,
                                    bg=CLR["bg_card"],
                                    highlightthickness=0)
        self.arc_canvas.pack(pady=10)
        self._draw_battery_arc(30)

        # Battery % label
        self.batt_pct_lbl = ctk.CTkLabel(left, text="30%",
                                          font=("Segoe UI", 40, "bold"),
                                          text_color=CLR["primary"])
        self.batt_pct_lbl.pack()

        self.charge_status_lbl = ctk.CTkLabel(left, text="⚡ Charging...",
                                               font=FONT["body"],
                                               text_color=CLR["primary"])
        self.charge_status_lbl.pack(pady=4)

        # Animated dots label
        self.anim_lbl = ctk.CTkLabel(left, text="● ● ●",
                                      font=FONT["small"],
                                      text_color=CLR["text_muted"])
        self.anim_lbl.pack()

        # Stop button
        ctk.CTkButton(
            left,
            text="🛑  Stop Charging",
            height=44, corner_radius=12,
            fg_color=CLR["error"],
            hover_color="#B91C1C",
            font=FONT["h4"],
            command=self._stop_charging,
        ).pack(fill="x", padx=20, pady=(16, 20))

        # Right – stats
        right = ctk.CTkScrollableFrame(content, fg_color=CLR["bg"], corner_radius=0)
        right.grid(row=0, column=1, padx=(10, 20), pady=20, sticky="nsew")

        ctk.CTkLabel(right, text="📊  Session Statistics",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 12))

        self.stat_cards: dict[str, ctk.CTkLabel] = {}
        stat_defs = [
            ("energy",    "⚡  Energy Consumed", "0.000 kWh", CLR["primary"]),
            ("cost",      "💰  Current Cost",    "₹0.00",     CLR["secondary"]),
            ("elapsed",   "⏱  Time Elapsed",     "0.00 hrs",   CLR["accent"]),
            ("remaining", "⏳  Time Remaining",  "—",          CLR["warning"]),
            ("target",    "🎯  Target Battery",   "—",          CLR["text_muted"]),
            ("charger",   "🔌  Charger Type",     "—",          CLR["text_muted"]),
            ("slot",      "📍  Slot Number",       "—",          CLR["text_muted"]),
        ]
        for key, label, default, color in stat_defs:
            card = ctk.CTkFrame(right, fg_color=CLR["bg_card"],
                                corner_radius=12,
                                border_width=1, border_color=CLR["border"])
            card.pack(fill="x", pady=6)
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=12)

            badge = ctk.CTkFrame(row, fg_color=_tint(color),
                                 corner_radius=8, width=36, height=36)
            badge.pack(side="left")
            badge.pack_propagate(False)
            ctk.CTkLabel(badge, text=label.split()[0],
                         font=("Segoe UI Emoji", 14)).place(relx=0.5, rely=0.5,
                                                             anchor="center")

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", padx=10, fill="x", expand=True)
            ctk.CTkLabel(info, text=label[2:].strip(),
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack(anchor="w")
            val_lbl = ctk.CTkLabel(info, text=default,
                                   font=FONT["h4"],
                                   text_color=color)
            val_lbl.pack(anchor="w")
            self.stat_cards[key] = val_lbl

        # Station info
        booking = db.fetch_one("SELECT b.*, s.StationName, s.Address FROM Bookings b "
                               "JOIN Stations s ON b.StationID=s.StationID "
                               "WHERE b.BookingID=?", (self.booking_id,))
        if booking:
            info_card = ctk.CTkFrame(right, fg_color=CLR["sidebar"],
                                     corner_radius=12)
            info_card.pack(fill="x", pady=(12, 0))
            ctk.CTkLabel(info_card, text=f"⚡  {booking.get('StationName','')}",
                         font=FONT["h4"],
                         text_color=CLR["text_white"]).pack(padx=16, pady=(14, 4),
                                                             anchor="w")
            ctk.CTkLabel(info_card, text=f"📍 {booking.get('Address','')}",
                         font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(padx=16, pady=(0, 14),
                                                             anchor="w")
            self.stat_cards["charger"].configure(
                text=booking.get("ChargerType", "—"))
            self.stat_cards["slot"].configure(
                text=str(booking.get("SlotNumber", "—")))
            self.stat_cards["target"].configure(
                text=f"{booking.get('BatteryAfter', 100):.0f}%")

    # ------------------------------------------------------------------
    def _draw_battery_arc(self, pct: float) -> None:
        c = self.arc_canvas
        c.delete("arc")
        cx, cy, r = 120, 120, 90
        # Background ring
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      outline=CLR["border"], width=18, tags="arc")
        # Colored arc
        if pct > 0:
            color = (CLR["success"] if pct >= 60
                     else CLR["warning"] if pct >= 30
                     else CLR["error"])
            extent = 360 * pct / 100
            c.create_arc(cx - r, cy - r, cx + r, cy + r,
                         start=90, extent=-extent,
                         outline=color, width=18,
                         style="arc", tags="arc")
        # Inner circle
        c.create_oval(cx - 70, cy - 70, cx + 70, cy + 70,
                      fill=CLR["bg_card"], outline="", tags="arc")
        # Animated lightning bolt
        bolt_pts = [
            cx + 8, cy - 30,
            cx - 5, cy,
            cx + 4, cy,
            cx - 8, cy + 30,
            cx + 5, cy - 2,
            cx - 4, cy - 2,
        ]
        bolt_color = CLR["accent"] if pct < 100 else CLR["success"]
        c.create_polygon(bolt_pts, fill=bolt_color, outline="", tags="arc")

    def _start_polling(self) -> None:
        self._poll()

    def _poll(self) -> None:
        if not self._running:
            return
        try:
            progress = bk.get_charging_progress(self.booking_id)
            if progress:
                self._update_ui(progress)
                if progress.get("IsComplete"):
                    self._on_complete()
                    return
        except Exception:
            pass
        self._anim_step += 1
        self._animate_dots()
        self.after(2000, self._poll)

    def _update_ui(self, p: dict) -> None:
        pct = p.get("CurrentBattery", 0)
        self._draw_battery_arc(pct)
        self.batt_pct_lbl.configure(text=f"{pct:.1f}%")

        color = (CLR["success"] if pct >= 60
                 else CLR["warning"] if pct >= 30
                 else CLR["error"])
        self.batt_pct_lbl.configure(text_color=color)

        self.stat_cards["energy"].configure(
            text=f"{p.get('EnergyConsumed', 0):.3f} kWh")
        self.stat_cards["cost"].configure(
            text=f"₹{p.get('CurrentCost', 0):.2f}")
        self.stat_cards["elapsed"].configure(
            text=f"{p.get('ElapsedHours', 0):.2f} hrs")
        self.stat_cards["remaining"].configure(
            text=f"{p.get('RemainingHours', 0):.2f} hrs")

    def _animate_dots(self) -> None:
        patterns = ["●  ○  ○", "○  ●  ○", "○  ○  ●", "●  ●  ○",
                    "○  ●  ●", "●  ●  ●"]
        try:
            self.anim_lbl.configure(text=patterns[self._anim_step % len(patterns)])
        except Exception:
            pass

    def _on_complete(self) -> None:
        self._running = False
        self.charge_status_lbl.configure(text="✅ Charging Complete!",
                                          text_color=CLR["success"])
        self.anim_lbl.configure(text="")
        bk.complete_charging(self.booking_id)
        self.after(2000, lambda: self.navigate("payment",
                                                booking_id=self.booking_id))

    def _stop_charging(self) -> None:
        self._running = False
        ok, msg = bk.complete_charging(self.booking_id)
        self.navigate("payment", booking_id=self.booking_id)
