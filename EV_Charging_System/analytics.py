"""
analytics.py - Charts, Analytics & Reports
EV Charging Station Allotment System

Provides data for:
  - Daily/weekly/monthly charging trends
  - Revenue analytics
  - Station utilisation
  - Peak hour detection
  - Energy consumption analytics
  - Matplotlib figure generators for admin dashboard
"""

import datetime
import matplotlib
matplotlib.use("Agg")          # non-interactive backend for embedding
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.figure import Figure
import database as db
import station as st


# ---------------------------------------------------------------------------
# Colour palette (matches UI theme)
# ---------------------------------------------------------------------------
GREEN  = "#16A34A"
BLUE   = "#2563EB"
ORANGE = "#F59E0B"
RED    = "#EF4444"
PURPLE = "#8B5CF6"
BG     = "#F9FAFB"
COLORS = [GREEN, BLUE, ORANGE, RED, PURPLE, "#06B6D4", "#EC4899", "#84CC16"]


# ---------------------------------------------------------------------------
# Summary stats (used by admin dashboard cards)
# ---------------------------------------------------------------------------
def get_summary_stats() -> dict:
    """Return high-level KPI numbers for admin dashboard cards."""
    total_users = db.fetch_one("SELECT COUNT(*) AS C FROM Users WHERE Role='user'")
    today_str   = datetime.date.today().isoformat()

    today_bookings = db.fetch_one(
        "SELECT COUNT(*) AS C FROM Bookings WHERE DATE(BookingTime)=?", (today_str,)
    )
    active_bookings = db.fetch_one(
        "SELECT COUNT(*) AS C FROM Bookings WHERE Status='Active'"
    )
    waiting_bookings = db.fetch_one(
        "SELECT COUNT(*) AS C FROM Bookings WHERE Status='Waiting'"
    )
    revenue = db.fetch_one(
        "SELECT COALESCE(SUM(TotalAmount),0) AS R FROM Payments WHERE PaymentStatus='Paid'"
    )
    today_revenue = db.fetch_one(
        "SELECT COALESCE(SUM(TotalAmount),0) AS R FROM Payments "
        "WHERE PaymentStatus='Paid' AND DATE(PaidAt)=?", (today_str,)
    )
    total_stations = db.fetch_one(
        "SELECT COUNT(*) AS C FROM Stations WHERE IsActive=1"
    )
    total_chargers = db.fetch_one(
        "SELECT COALESCE(SUM(TotalChargers),0) AS C FROM Stations WHERE IsActive=1"
    )
    available_chargers = db.fetch_one(
        "SELECT COALESCE(SUM(ChargersAvailable),0) AS C FROM Stations WHERE IsActive=1"
    )
    occupied_chargers = (total_chargers["C"] or 0) - (available_chargers["C"] or 0)

    return {
        "TotalUsers":        total_users["C"]          if total_users else 0,
        "TodayBookings":     today_bookings["C"]       if today_bookings else 0,
        "ActiveSessions":    active_bookings["C"]      if active_bookings else 0,
        "WaitingVehicles":   waiting_bookings["C"]     if waiting_bookings else 0,
        "TotalRevenue":      revenue["R"]              if revenue else 0,
        "TodayRevenue":      today_revenue["R"]        if today_revenue else 0,
        "TotalStations":     total_stations["C"]       if total_stations else 0,
        "TotalChargers":     total_chargers["C"]       if total_chargers else 0,
        "AvailableChargers": available_chargers["C"]   if available_chargers else 0,
        "OccupiedChargers":  occupied_chargers,
    }


# ---------------------------------------------------------------------------
# Chart helpers – return matplotlib Figure objects for embedding in CTk
# ---------------------------------------------------------------------------
def _base_fig(w: float = 6, h: float = 3.5) -> tuple[Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(w, h), facecolor=BG,
                           constrained_layout=True)   # replaces tight_layout
    ax.set_facecolor(BG)
    ax.tick_params(colors="#6B7280", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("#E5E7EB")
    return fig, ax


def chart_daily_bookings(days: int = 14) -> Figure:
    """Bar chart: bookings per day for last `days` days."""
    rows = db.fetch_all(
        """SELECT DATE(BookingTime) AS Day, COUNT(*) AS Count
           FROM Bookings
           WHERE DATE(BookingTime) >= DATE('now', ?)
           GROUP BY Day ORDER BY Day""",
        (f"-{days} days",)
    )
    labels = [r["Day"][5:] for r in rows]  # MM-DD
    values = [r["Count"] for r in rows]

    fig, ax = _base_fig()
    bars = ax.bar(labels, values, color=GREEN, alpha=0.85, width=0.6)
    ax.set_title("Daily Bookings (Last 14 Days)", color=BLUE, fontsize=10, fontweight="bold")
    ax.set_ylabel("Bookings", color="#6B7280", fontsize=8)
    ax.set_xlabel("Date", color="#6B7280", fontsize=8)
    plt.xticks(rotation=45, ha="right")
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(val), ha="center", va="bottom", fontsize=7, color="#374151")
    return fig


def chart_revenue_trend(months: int = 6) -> Figure:
    """Line chart: monthly revenue."""
    rows = db.fetch_all(
        """SELECT strftime('%Y-%m', PaidAt) AS Month,
                  SUM(TotalAmount) AS Revenue
           FROM Payments
           WHERE PaymentStatus='Paid'
             AND PaidAt >= DATE('now', ?)
           GROUP BY Month ORDER BY Month""",
        (f"-{months} months",)
    )
    labels = [r["Month"] for r in rows]
    values = [r["Revenue"] or 0 for r in rows]

    fig, ax = _base_fig()
    ax.plot(labels, values, color=BLUE, linewidth=2.5, marker="o",
            markerfacecolor=ORANGE, markeredgecolor=BLUE, markersize=7)
    ax.fill_between(labels, values, alpha=0.12, color=BLUE)
    ax.set_title("Monthly Revenue Trend", color=BLUE, fontsize=10, fontweight="bold")
    ax.set_ylabel("Revenue (₹)", color="#6B7280", fontsize=8)
    plt.xticks(rotation=30, ha="right")
    return fig


def chart_station_usage() -> Figure:
    """Horizontal bar chart: bookings per station."""
    rows = db.fetch_all(
        """SELECT s.StationName, COUNT(b.BookingID) AS Count
           FROM Stations s
           LEFT JOIN Bookings b ON s.StationID=b.StationID
             AND b.Status != 'Cancelled'
           WHERE s.IsActive=1
           GROUP BY s.StationID
           ORDER BY Count DESC LIMIT 8"""
    )
    labels = [r["StationName"][:20] for r in rows]
    values = [r["Count"] for r in rows]
    colors_list = COLORS[:len(labels)]

    fig, ax = _base_fig(6, max(3, len(labels) * 0.55))
    bars = ax.barh(labels, values, color=colors_list, alpha=0.85)
    ax.set_title("Station Usage (Total Bookings)", color=BLUE,
                 fontsize=10, fontweight="bold")
    ax.set_xlabel("Bookings", color="#6B7280", fontsize=8)
    ax.invert_yaxis()
    for bar, val in zip(bars, values):
        ax.text(val + 0.2, bar.get_y() + bar.get_height()/2,
                str(val), va="center", fontsize=8, color="#374151")
    return fig


def chart_peak_hours() -> Figure:
    """Bar chart: bookings per hour of day."""
    rows = st.get_peak_hours()
    hours  = [int(r["Hour"]) for r in rows]
    counts = [r["Count"] for r in rows]

    # Fill missing hours with 0
    all_hours  = list(range(24))
    hour_map   = dict(zip(hours, counts))
    all_counts = [hour_map.get(h, 0) for h in all_hours]
    bar_colors = [ORANGE if all_counts[h] == max(all_counts) else GREEN
                  for h in all_hours]

    fig, ax = _base_fig(7, 3.5)
    ax.bar([f"{h:02d}" for h in all_hours], all_counts,
           color=bar_colors, alpha=0.85, width=0.7)
    ax.set_title("Peak Hours Analysis", color=BLUE, fontsize=10, fontweight="bold")
    ax.set_xlabel("Hour of Day", color="#6B7280", fontsize=8)
    ax.set_ylabel("Bookings", color="#6B7280", fontsize=8)
    plt.xticks(rotation=45, ha="right", fontsize=7)

    peak_patch = mpatches.Patch(color=ORANGE, label="Peak Hour")
    norm_patch = mpatches.Patch(color=GREEN,  label="Normal")
    ax.legend(handles=[peak_patch, norm_patch], fontsize=8)
    return fig


def chart_charger_availability() -> Figure:
    """Pie chart: available vs occupied chargers."""
    stats = get_summary_stats()
    avail    = stats.get("AvailableChargers", 0)
    occupied = stats.get("OccupiedChargers", 0)

    fig, ax = _base_fig(4, 4)
    if avail + occupied == 0:
        ax.text(0.5, 0.5, "No Data", ha="center", va="center", fontsize=12)
    else:
        wedges, texts, autotexts = ax.pie(
            [avail, occupied],
            labels=["Available", "Occupied"],
            colors=[GREEN, RED],
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
        )
        for at in autotexts:
            at.set_fontsize(9)
            at.set_color("white")
            at.set_fontweight("bold")
    ax.set_title("Charger Status", color=BLUE, fontsize=10, fontweight="bold")
    return fig


def chart_vehicle_types() -> Figure:
    """Donut chart: distribution of vehicle types registered."""
    rows = db.fetch_all(
        "SELECT VehicleType, COUNT(*) AS Count FROM Vehicles GROUP BY VehicleType"
    )
    labels = [r["VehicleType"] for r in rows]
    values = [r["Count"] for r in rows]

    fig, ax = _base_fig(4, 4)
    if not values:
        ax.text(0.5, 0.5, "No Data", ha="center", va="center", fontsize=12)
    else:
        wedges, texts, autotexts = ax.pie(
            values, labels=labels,
            colors=COLORS[:len(labels)],
            autopct="%1.1f%%",
            startangle=90,
            pctdistance=0.75,
            wedgeprops={"edgecolor": "white", "linewidth": 2, "width": 0.55}
        )
        for at in autotexts:
            at.set_fontsize(8)
    ax.set_title("Vehicle Types", color=BLUE, fontsize=10, fontweight="bold")
    return fig


def chart_energy_consumption(days: int = 7) -> Figure:
    """Area chart: daily energy consumed."""
    rows = db.fetch_all(
        """SELECT DATE(Date) AS Day, SUM(EnergyConsumed) AS Energy
           FROM ChargingHistory
           WHERE DATE(Date) >= DATE('now', ?)
           GROUP BY Day ORDER BY Day""",
        (f"-{days} days",)
    )
    labels = [r["Day"][5:] for r in rows]
    values = [r["Energy"] or 0 for r in rows]

    fig, ax = _base_fig()
    ax.plot(labels, values, color=ORANGE, linewidth=2, marker="s",
            markerfacecolor=ORANGE, markersize=6)
    ax.fill_between(labels, values, alpha=0.15, color=ORANGE)
    ax.set_title("Daily Energy Consumption (kWh)", color=BLUE,
                 fontsize=10, fontweight="bold")
    ax.set_ylabel("Energy (kWh)", color="#6B7280", fontsize=8)
    plt.xticks(rotation=30, ha="right")
    return fig


# ---------------------------------------------------------------------------
# Tabular report data
# ---------------------------------------------------------------------------
def get_booking_report(period: str = "today") -> list:
    """Return booking records for admin report table."""
    if period == "today":
        where = "DATE(b.BookingTime) = DATE('now')"
    elif period == "week":
        where = "b.BookingTime >= DATE('now', '-7 days')"
    elif period == "month":
        where = "b.BookingTime >= DATE('now', '-30 days')"
    else:
        where = "1=1"

    return db.fetch_all(
        f"""SELECT b.BookingID, u.Name, s.StationName,
                   b.ChargerType, b.Status, b.BookingTime,
                   b.EstimatedCost
            FROM Bookings b
            JOIN Users    u ON b.UserID=u.UserID
            JOIN Stations s ON b.StationID=s.StationID
            WHERE {where}
            ORDER BY b.BookingTime DESC"""
    )


def get_revenue_report(period: str = "monthly") -> list:
    """Return revenue breakdown for admin."""
    period_map = {
        "daily":   "strftime('%Y-%m-%d', PaidAt)",
        "weekly":  "strftime('%Y-W%W', PaidAt)",
        "monthly": "strftime('%Y-%m', PaidAt)",
    }
    group_expr = period_map.get(period, period_map["monthly"])
    return db.fetch_all(
        f"""SELECT {group_expr} AS Period,
                   COUNT(*)           AS Transactions,
                   SUM(TotalAmount)   AS Revenue,
                   AVG(TotalAmount)   AS AvgAmount
            FROM Payments
            WHERE PaymentStatus='Paid'
            GROUP BY Period
            ORDER BY Period DESC
            LIMIT 24"""
    )


def get_station_utilisation_report() -> list:
    """Return utilisation stats for all stations."""
    return [st.get_station_utilisation(s["StationID"])
            for s in st.get_all_stations(active_only=True)]


def get_user_activity_report() -> list:
    """Top users by energy consumed."""
    return db.fetch_all(
        """SELECT u.Name, u.Email,
                  COUNT(h.HistoryID)      AS Sessions,
                  SUM(h.EnergyConsumed)   AS TotalEnergy,
                  SUM(h.Cost)             AS TotalSpent
           FROM ChargingHistory h
           JOIN Users u ON h.UserID=u.UserID
           GROUP BY h.UserID
           ORDER BY TotalSpent DESC
           LIMIT 20"""
    )
