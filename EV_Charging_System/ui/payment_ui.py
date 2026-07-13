"""
ui/payment_ui.py - Payment Screen
EV Charging Station Allotment System
Show booking details, select payment mode, generate invoice/QR.
"""
import customtkinter as ctk
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import auth, database as db, payment as pay


class PaymentPage(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback, booking_id=None):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate   = navigate_callback
        self.booking_id = booking_id
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=CLR["sidebar"],
                           corner_radius=0, height=64)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        ctk.CTkLabel(hdr, text="💳  Payment",
                     font=FONT["h3"],
                     text_color=CLR["text_white"]).pack(side="left", padx=20, pady=16)

        # Scroll content
        scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"])
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0, 1), weight=1)

        booking = db.fetch_one(
            """SELECT b.*, u.Name, u.Email, u.Phone,
                      s.StationName, s.Address, s.PricePerkWh,
                      v.VehicleNumber, v.VehicleType, v.BatteryCapacity
               FROM Bookings b
               JOIN Users    u ON b.UserID=u.UserID
               JOIN Stations s ON b.StationID=s.StationID
               JOIN Vehicles v ON b.VehicleID=v.VehicleID
               WHERE b.BookingID=?""",
            (self.booking_id,)
        )
        payment_rec = db.get_payment_by_booking(self.booking_id)

        if not booking:
            ctk.CTkLabel(scroll, text="Booking not found.",
                         font=FONT["h4"],
                         text_color=CLR["error"]).pack(pady=40)
            return

        already_paid = (payment_rec and
                        payment_rec.get("PaymentStatus") == "Paid")

        # Booking summary card
        summ = ctk.CTkFrame(scroll, fg_color=CLR["sidebar"],
                            corner_radius=14)
        summ.grid(row=0, column=0, columnspan=2,
                  padx=20, pady=(20, 10), sticky="ew")
        summ.grid_columnconfigure((0, 1, 2), weight=1)

        for col, (icon, title, val) in enumerate([
            ("📋", "Booking ID",   f"#{booking['BookingID']}"),
            ("⚡", "Station",      booking.get("StationName", "")[:24]),
            ("🔌", "Charger Type", booking.get("ChargerType", "—")),
        ]):
            f = ctk.CTkFrame(summ, fg_color="transparent")
            f.grid(row=0, column=col, padx=20, pady=16)
            ctk.CTkLabel(f, text=icon + " " + title,
                         font=FONT["tiny"],
                         text_color=CLR["text_muted"]).pack()
            ctk.CTkLabel(f, text=val,
                         font=FONT["h4"],
                         text_color=CLR["text_white"]).pack()

        # Cost breakdown card
        cost = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                            corner_radius=14,
                            border_width=1, border_color=CLR["border"])
        cost.grid(row=1, column=0, padx=(20, 10), pady=10, sticky="nsew")
        ci = ctk.CTkFrame(cost, fg_color="transparent")
        ci.pack(padx=20, pady=20, fill="x")

        ctk.CTkLabel(ci, text="💰  Cost Breakdown",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 14))

        base   = payment_rec["Amount"]    if payment_rec else 0
        gst    = payment_rec["GST"]       if payment_rec else 0
        total  = payment_rec["TotalAmount"] if payment_rec else 0

        rows_data = [
            ("Energy Consumed",  f"~{booking.get('EstimatedTime',0):.2f} hrs"),
            ("Base Amount",      f"₹{base:.2f}"),
            ("GST (18%)",        f"₹{gst:.2f}"),
        ]
        for label, val in rows_data:
            r = ctk.CTkFrame(ci, fg_color=CLR["bg"], corner_radius=8)
            r.pack(fill="x", pady=4)
            ctk.CTkLabel(r, text=label, font=FONT["small"],
                         text_color=CLR["text_muted"]).pack(side="left", padx=12, pady=10)
            ctk.CTkLabel(r, text=val, font=FONT["body"],
                         text_color=CLR["text"]).pack(side="right", padx=12)

        # Divider
        ctk.CTkFrame(ci, height=1, fg_color=CLR["border"]).pack(fill="x", pady=6)
        total_row = ctk.CTkFrame(ci, fg_color=CLR["primary_light"], corner_radius=10)
        total_row.pack(fill="x")
        ctk.CTkLabel(total_row, text="Total Payable",
                     font=FONT["h4"],
                     text_color=CLR["primary"]).pack(side="left", padx=16, pady=12)
        ctk.CTkLabel(total_row, text=f"₹{total:.2f}",
                     font=("Segoe UI", 22, "bold"),
                     text_color=CLR["primary"]).pack(side="right", padx=16)

        if already_paid:
            ctk.CTkLabel(ci,
                         text=f"✅  Payment already completed via "
                              f"{payment_rec.get('PaymentMode','N/A')}",
                         font=FONT["body"],
                         text_color=CLR["success"]).pack(pady=10)

        # Payment method card
        pmt = ctk.CTkFrame(scroll, fg_color=CLR["bg_card"],
                           corner_radius=14,
                           border_width=1, border_color=CLR["border"])
        pmt.grid(row=1, column=1, padx=(10, 20), pady=10, sticky="nsew")
        pi = ctk.CTkFrame(pmt, fg_color="transparent")
        pi.pack(padx=20, pady=20, fill="both", expand=True)

        ctk.CTkLabel(pi, text="🏦  Select Payment Method",
                     font=FONT["h4"],
                     text_color=CLR["text"]).pack(anchor="w", pady=(0, 14))

        self.pay_mode_var = ctk.StringVar(value="UPI")
        method_icons = {
            "UPI": "📱",
            "Card": "💳",
            "Net Banking": "🏦",
            "Wallet": "👛",
            "Cash": "💵",
        }
        for mode, icon in method_icons.items():
            row_f = ctk.CTkFrame(pi, fg_color=CLR["bg"], corner_radius=10)
            row_f.pack(fill="x", pady=4)
            ctk.CTkRadioButton(row_f, text=f"  {icon}  {mode}",
                               variable=self.pay_mode_var,
                               value=mode,
                               font=FONT["body"],
                               text_color=CLR["text"],
                               fg_color=CLR["primary"],
                               ).pack(padx=12, pady=10, anchor="w")

        self.pay_msg = ctk.CTkLabel(pi, text="", font=FONT["small"],
                                    text_color=CLR["success"])
        self.pay_msg.pack(pady=6)

        if not already_paid:
            ctk.CTkButton(
                pi, text="Pay Now  →",
                height=46, corner_radius=12,
                fg_color=CLR["primary"],
                hover_color=CLR["primary_dark"],
                font=("Segoe UI", 14, "bold"),
                command=self._process_payment,
            ).pack(fill="x", pady=(8, 0))
        else:
            ctk.CTkButton(
                pi, text="Go to Dashboard",
                height=46, corner_radius=12,
                fg_color=CLR["secondary"],
                hover_color=CLR["secondary_dk"],
                font=("Segoe UI", 14, "bold"),
                command=lambda: self.navigate("dashboard"),
            ).pack(fill="x", pady=(8, 0))

        # Invoice / QR buttons
        actions = ctk.CTkFrame(scroll, fg_color="transparent")
        actions.grid(row=2, column=0, columnspan=2,
                     padx=20, pady=10, sticky="ew")
        for text, cmd in [
            ("🧾  Generate Invoice PDF",  self._gen_invoice),
            ("📷  Generate QR Receipt",   self._gen_qr),
            ("🏠  Back to Dashboard",     lambda: self.navigate("dashboard")),
        ]:
            ctk.CTkButton(actions, text=text, height=40, corner_radius=10,
                          fg_color=CLR["bg_card"],
                          border_width=1, border_color=CLR["border"],
                          text_color=CLR["text"],
                          hover_color=CLR["primary_light"],
                          font=FONT["body"],
                          command=cmd,
                          ).pack(side="left", padx=8)

    # ------------------------------------------------------------------
    def _process_payment(self) -> None:
        ok, msg, _ = pay.process_payment(self.booking_id, self.pay_mode_var.get())
        color = CLR["success"] if ok else CLR["error"]
        self.pay_msg.configure(text=f"{'✅' if ok else '⚠'}  {msg}",
                               text_color=color)
        if ok:
            self.after(800, lambda: self._build())

    def _gen_invoice(self) -> None:
        ok, path = pay.generate_invoice_pdf(self.booking_id)
        if ok:
            self.pay_msg.configure(text=f"✅  Invoice saved: {os.path.basename(path)}",
                                   text_color=CLR["success"])
            try:
                os.startfile(path)
            except Exception:
                pass
        else:
            self.pay_msg.configure(text=f"⚠  {path}", text_color=CLR["error"])

    def _gen_qr(self) -> None:
        ok, path = pay.generate_qr_code(self.booking_id)
        if ok:
            self.pay_msg.configure(text=f"✅  QR saved: {os.path.basename(path)}",
                                   text_color=CLR["success"])
        else:
            self.pay_msg.configure(text=f"⚠  {path}", text_color=CLR["error"])
