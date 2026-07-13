"""
payment.py - Payment Processing & Invoice Generation
EV Charging Station Allotment System

Handles:
  - Process payment (UPI / Card / Net Banking / Wallet / Cash)
  - Generate PDF invoice via reportlab
  - Generate QR code for booking receipt
  - Export history to Excel via openpyxl
"""
from __future__ import annotations

import os
import datetime
import database as db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

PAYMENT_MODES = ["UPI", "Card", "Net Banking", "Wallet", "Cash"]
GST_RATE = 0.18


# ---------------------------------------------------------------------------
# Payment processing
# ---------------------------------------------------------------------------
def process_payment(booking_id: int, payment_mode: str,
                    upi_id: str = "",
                    card_last4: str = "") -> tuple[bool, str, dict | None]:
    """
    Mark a booking's payment as paid.
    Returns (success, message, payment_dict | None).
    """
    if payment_mode not in PAYMENT_MODES:
        return False, f"Invalid payment mode. Choose: {', '.join(PAYMENT_MODES)}", None

    payment = db.get_payment_by_booking(booking_id)
    if not payment:
        return False, "Payment record not found.", None

    if payment["PaymentStatus"] == "Paid":
        # Already paid (e.g. auto-paid when charging completed) — return success
        # so the UI can show the invoice/receipt without blocking the user.
        updated = db.get_payment_by_booking(booking_id)
        return True, (f"Payment of ₹{updated['TotalAmount']:.2f} already completed "
                      f"via {updated.get('PaymentMode','N/A')}. "
                      f"You can download your invoice below."), dict(updated)

    if payment["PaymentStatus"] == "Refunded":
        return False, "This booking was refunded.", None

    now = datetime.datetime.now().isoformat()
    try:
        db.execute_query(
            """UPDATE Payments
               SET PaymentMode=?, PaymentStatus='Paid', PaidAt=?
               WHERE BookingID=?""",
            (payment_mode, now, booking_id)
        )
        # Ensure booking is marked complete
        db.execute_query(
            "UPDATE Bookings SET Status='Completed', ChargingEnd=COALESCE(ChargingEnd,?) WHERE BookingID=?",
            (now, booking_id)
        )

        updated = db.get_payment_by_booking(booking_id)
        booking = db.fetch_one("SELECT b.*, u.Name, u.Email FROM Bookings b JOIN Users u ON b.UserID=u.UserID WHERE b.BookingID=?",
                               (booking_id,))
        if booking:
            db.add_notification(
                booking["UserID"],
                f"Payment of ₹{updated['TotalAmount']:.2f} received for Booking #{booking_id}. "
                f"Mode: {payment_mode}."
            )
        return True, f"Payment of ₹{updated['TotalAmount']:.2f} successful via {payment_mode}!", dict(updated)

    except Exception as e:
        return False, f"Payment failed: {str(e)}", None


def refund_payment(booking_id: int) -> tuple[bool, str]:
    """Process refund for cancelled booking."""
    payment = db.get_payment_by_booking(booking_id)
    if not payment:
        return False, "Payment not found."
    if payment["PaymentStatus"] not in ("Paid", "Pending"):
        return False, "Cannot refund this payment."
    db.execute_query(
        "UPDATE Payments SET PaymentStatus='Refunded' WHERE BookingID=?",
        (booking_id,)
    )
    return True, f"Refund of ₹{payment['TotalAmount']:.2f} initiated."


# ---------------------------------------------------------------------------
# PDF Invoice generation
# ---------------------------------------------------------------------------
def generate_invoice_pdf(booking_id: int) -> tuple[bool, str]:
    """
    Generate a PDF invoice for a booking.
    Returns (success, filepath | error_message).
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle,
            Paragraph, Spacer, HRFlowable
        )
        from reportlab.lib.units import cm
    except ImportError:
        return False, "reportlab not installed. Run: pip install reportlab"

    booking = db.fetch_one(
        """SELECT b.*, u.Name, u.Email, u.Phone,
                  s.StationName, s.Address, s.PricePerkWh,
                  v.VehicleNumber, v.VehicleType
           FROM Bookings b
           JOIN Users    u ON b.UserID    = u.UserID
           JOIN Stations s ON b.StationID = s.StationID
           JOIN Vehicles v ON b.VehicleID = v.VehicleID
           WHERE b.BookingID=?""",
        (booking_id,)
    )
    payment = db.get_payment_by_booking(booking_id)

    if not booking or not payment:
        return False, "Booking or payment data not found."

    filename  = f"Invoice_Booking_{booking_id}_{datetime.date.today()}.pdf"
    filepath  = os.path.join(REPORTS_DIR, filename)
    doc       = SimpleDocTemplate(filepath, pagesize=A4,
                                  rightMargin=2*cm, leftMargin=2*cm,
                                  topMargin=2*cm, bottomMargin=2*cm)

    styles  = getSampleStyleSheet()
    GREEN   = colors.HexColor("#16A34A")
    BLUE    = colors.HexColor("#2563EB")
    ORANGE  = colors.HexColor("#F59E0B")
    DARKGRAY = colors.HexColor("#374151")

    title_style = ParagraphStyle("Title", parent=styles["Title"],
                                 textColor=GREEN, fontSize=22, spaceAfter=6)
    sub_style   = ParagraphStyle("Sub", parent=styles["Normal"],
                                 textColor=BLUE, fontSize=11)
    body_style  = ParagraphStyle("Body", parent=styles["Normal"],
                                 fontSize=10, textColor=DARKGRAY)

    elements = []

    # Header
    elements.append(Paragraph("⚡ EV Charging Station", title_style))
    elements.append(Paragraph("Tax Invoice / Receipt", sub_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=GREEN))
    elements.append(Spacer(1, 0.4*cm))

    # Invoice meta
    meta_data = [
        ["Invoice No.", f"INV-{booking_id:05d}",
         "Date", datetime.date.today().strftime("%d %b %Y")],
        ["Booking ID", f"#{booking_id}",
         "Payment Mode", payment.get("PaymentMode", "N/A")],
        ["Payment Status", payment.get("PaymentStatus", "N/A"),
         "Paid On", (payment.get("PaidAt") or "")[:10]],
    ]
    meta_table = Table(meta_data, colWidths=[4*cm, 6*cm, 4*cm, 4*cm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME",    (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("FONTNAME",    (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",    (2, 0), (2, -1), "Helvetica-Bold"),
        ("TEXTCOLOR",   (0, 0), (0, -1), BLUE),
        ("TEXTCOLOR",   (2, 0), (2, -1), BLUE),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING",     (0, 0), (-1, -1), 6),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 0.5*cm))

    # Customer & Station details side by side
    left_data = [
        [Paragraph("<b>Customer Details</b>", body_style)],
        [f"Name   : {booking['Name']}"],
        [f"Email  : {booking['Email']}"],
        [f"Phone  : {booking['Phone']}"],
        [f"Vehicle: {booking['VehicleNumber']} ({booking['VehicleType']})"],
    ]
    right_data = [
        [Paragraph("<b>Station Details</b>", body_style)],
        [booking["StationName"]],
        [booking["Address"]],
        [f"Slot No: {booking['SlotNumber']}"],
        [f"Charger: {booking['ChargerType']}"],
    ]
    detail_table = Table(
        [[Table(left_data, colWidths=[9*cm]),
          Table(right_data, colWidths=[9*cm])]],
        colWidths=[9*cm, 9*cm]
    )
    detail_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements.append(detail_table)
    elements.append(Spacer(1, 0.5*cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    elements.append(Spacer(1, 0.3*cm))

    # Charges breakdown
    energy = booking.get("EstimatedCost", 0) / (1 + GST_RATE) / booking.get("PricePerkWh", 8)
    base_cost = payment.get("Amount", 0)
    gst       = payment.get("GST", 0)
    total     = payment.get("TotalAmount", 0)

    charges = [
        ["Description", "Details", "Amount"],
        ["Charging Time", f"{booking.get('EstimatedTime', 0):.2f} hrs",
         f"₹{base_cost:.2f}"],
        ["GST (18%)", "", f"₹{gst:.2f}"],
        ["", "", ""],
        [Paragraph("<b>Total Payable</b>", body_style), "",
         Paragraph(f"<b>₹{total:.2f}</b>", body_style)],
    ]
    charges_table = Table(charges, colWidths=[8*cm, 5*cm, 5*cm])
    charges_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.whitesmoke, colors.white]),
        ("BACKGROUND",  (0, -1), (-1, -1), colors.HexColor("#DCFCE7")),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING",     (0, 0), (-1, -1), 8),
        ("ALIGN",       (2, 0), (2, -1), "RIGHT"),
    ]))
    elements.append(charges_table)
    elements.append(Spacer(1, 0.5*cm))

    # Footer
    elements.append(HRFlowable(width="100%", thickness=1, color=GREEN))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(Paragraph(
        "Thank you for choosing EV Charging Station. "
        "Drive green, charge smart! 🌿",
        ParagraphStyle("Footer", parent=styles["Normal"],
                       textColor=GREEN, fontSize=9, alignment=1)
    ))

    doc.build(elements)
    return True, filepath


# ---------------------------------------------------------------------------
# QR code for booking receipt
# ---------------------------------------------------------------------------
def generate_qr_code(booking_id: int) -> tuple[bool, str]:
    """Generate a QR code image for the booking."""
    try:
        import qrcode
        from PIL import Image
    except ImportError:
        return False, "qrcode / Pillow not installed."

    booking = db.fetch_one("SELECT * FROM Bookings WHERE BookingID=?", (booking_id,))
    if not booking:
        return False, "Booking not found."

    data = (
        f"EV Charging Receipt\n"
        f"Booking ID : #{booking_id}\n"
        f"Station ID : {booking['StationID']}\n"
        f"Slot       : {booking['SlotNumber']}\n"
        f"Charger    : {booking['ChargerType']}\n"
        f"Status     : {booking['Status']}\n"
        f"Date       : {booking['BookingTime'][:10]}"
    )
    qr  = qrcode.make(data)
    path = os.path.join(REPORTS_DIR, f"QR_Booking_{booking_id}.png")
    qr.save(path)
    return True, path


# ---------------------------------------------------------------------------
# Export charging history to Excel
# ---------------------------------------------------------------------------
def export_history_excel(user_id: int) -> tuple[bool, str]:
    """Export user's charging history to an .xlsx file."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        return False, "openpyxl not installed. Run: pip install openpyxl"

    history = db.get_history_by_user(user_id)
    if not history:
        return False, "No history records found."

    user = db.get_user_by_id(user_id)
    wb   = openpyxl.Workbook()
    ws   = wb.active
    ws.title = "Charging History"

    # Title row
    ws.merge_cells("A1:G1")
    ws["A1"] = "EV Charging Station – Charging History"
    ws["A1"].font      = Font(bold=True, size=14, color="16A34A")
    ws["A1"].alignment = Alignment(horizontal="center")

    ws["A2"] = f"User: {user.get('Name', '')} | Email: {user.get('Email', '')}"
    ws["A2"].font = Font(italic=True, size=10)
    ws.merge_cells("A2:G2")

    # Header
    headers = ["#", "Booking ID", "Station", "Date",
               "Energy (kWh)", "Cost (₹)", "Duration (hrs)"]
    header_fill = PatternFill("solid", fgColor="16A34A")
    header_font = Font(bold=True, color="FFFFFF")

    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for row_idx, record in enumerate(history, 1):
        row_fill = PatternFill("solid", fgColor="F0FDF4") if row_idx % 2 == 0 else None
        row_data = [
            row_idx,
            record.get("BookingID"),
            record.get("StationName", ""),
            record.get("Date", "")[:10],
            round(record.get("EnergyConsumed", 0), 3),
            round(record.get("Cost", 0), 2),
            round(record.get("Duration", 0), 2),
        ]
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx + 4, column=col_idx, value=value)
            if row_fill:
                cell.fill = row_fill

    # Summary row
    summary_row = len(history) + 5
    ws.cell(row=summary_row, column=1, value="TOTAL").font = Font(bold=True)
    ws.cell(row=summary_row, column=5,
            value=round(sum(r["EnergyConsumed"] for r in history), 3)).font = Font(bold=True)
    ws.cell(row=summary_row, column=6,
            value=round(sum(r["Cost"] for r in history), 2)).font = Font(bold=True)

    # Auto-fit columns
    for col_idx in range(1, 8):
        ws.column_dimensions[get_column_letter(col_idx)].width = 18

    filename = f"History_{user_id}_{datetime.date.today()}.xlsx"
    filepath = os.path.join(REPORTS_DIR, filename)
    wb.save(filepath)
    return True, filepath


# ---------------------------------------------------------------------------
# Export history to PDF (report format)
# ---------------------------------------------------------------------------
def export_history_pdf(user_id: int) -> tuple[bool, str]:
    """Export charging history as a PDF report."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        )
        from reportlab.lib.units import cm
    except ImportError:
        return False, "reportlab not installed."

    history = db.get_history_by_user(user_id)
    user    = db.get_user_by_id(user_id)
    if not history:
        return False, "No history records."

    filename = f"History_{user_id}_{datetime.date.today()}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)
    doc      = SimpleDocTemplate(filepath, pagesize=A4,
                                 rightMargin=2*cm, leftMargin=2*cm,
                                 topMargin=2*cm, bottomMargin=2*cm)
    styles   = getSampleStyleSheet()
    GREEN    = colors.HexColor("#16A34A")
    elements = []

    elements.append(Paragraph("⚡ EV Charging Station – History Report",
                               ParagraphStyle("H", parent=styles["Title"],
                                              textColor=GREEN, fontSize=18)))
    elements.append(Paragraph(
        f"User: {user.get('Name','')} | Date: {datetime.date.today()}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 0.5*cm))

    headers = ["#", "Booking ID", "Station", "Date", "Energy (kWh)", "Cost (₹)", "Duration"]
    table_data = [headers]
    for i, r in enumerate(history, 1):
        table_data.append([
            i,
            r.get("BookingID"),
            r.get("StationName", "")[:25],
            r.get("Date", "")[:10],
            f"{r.get('EnergyConsumed', 0):.3f}",
            f"₹{r.get('Cost', 0):.2f}",
            f"{r.get('Duration', 0):.2f} hrs",
        ])

    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING",     (0, 0), (-1, -1), 6),
        ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
    ]))
    elements.append(table)

    doc.build(elements)
    return True, filepath


# ---------------------------------------------------------------------------
# Admin revenue report export
# ---------------------------------------------------------------------------
def export_revenue_report(period: str = "monthly") -> tuple[bool, str]:
    """Generate revenue report PDF for admin."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        )
        from reportlab.lib.units import cm
    except ImportError:
        return False, "reportlab not installed."

    period_map = {
        "daily":   "strftime('%Y-%m-%d', PaidAt)",
        "weekly":  "strftime('%Y-W%W', PaidAt)",
        "monthly": "strftime('%Y-%m', PaidAt)",
    }
    group_expr = period_map.get(period, period_map["monthly"])

    rows = db.fetch_all(
        f"""SELECT {group_expr} AS Period,
                   COUNT(*) AS Transactions,
                   SUM(TotalAmount) AS Revenue,
                   AVG(TotalAmount) AS AvgAmount
            FROM Payments
            WHERE PaymentStatus='Paid'
            GROUP BY Period
            ORDER BY Period DESC
            LIMIT 24"""
    )

    filename = f"Revenue_{period}_{datetime.date.today()}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)
    doc      = SimpleDocTemplate(filepath, pagesize=A4,
                                 rightMargin=2*cm, leftMargin=2*cm,
                                 topMargin=2*cm, bottomMargin=2*cm)
    styles   = getSampleStyleSheet()
    GREEN    = colors.HexColor("#16A34A")
    elements = []

    elements.append(Paragraph(
        f"⚡ EV Charging – Revenue Report ({period.capitalize()})",
        ParagraphStyle("H", parent=styles["Title"], textColor=GREEN, fontSize=18)
    ))
    elements.append(Paragraph(f"Generated: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}",
                               styles["Normal"]))
    elements.append(Spacer(1, 0.5*cm))

    headers   = ["Period", "Transactions", "Revenue (₹)", "Avg Amount (₹)"]
    table_data = [headers]
    for r in rows:
        table_data.append([
            r.get("Period", ""),
            r.get("Transactions", 0),
            f"₹{r.get('Revenue', 0):.2f}",
            f"₹{r.get('AvgAmount', 0):.2f}",
        ])

    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING",     (0, 0), (-1, -1), 8),
        ("ALIGN",       (1, 0), (-1, -1), "CENTER"),
    ]))
    elements.append(table)
    doc.build(elements)
    return True, filepath
