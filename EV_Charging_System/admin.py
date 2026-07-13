"""
admin.py - Admin Dashboard Logic
EV Charging Station Allotment System

Handles:
  - Admin authentication guard
  - User management
  - Station management
  - Booking management
  - Reports generation
  - System monitoring
"""
from __future__ import annotations

import database as db
import station as st
import analytics
import payment as pay
from auth import get_current_user, is_admin


# ---------------------------------------------------------------------------
# Auth guard
# ---------------------------------------------------------------------------
def require_admin() -> bool:
    """Returns True if current user is admin; raises if not."""
    if not is_admin():
        raise PermissionError("Admin access required.")
    return True


# ---------------------------------------------------------------------------
# Dashboard overview
# ---------------------------------------------------------------------------
def get_dashboard_data() -> dict:
    """Return all KPI data needed for the admin dashboard cards."""
    require_admin()
    return analytics.get_summary_stats()


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------
def get_all_users() -> list:
    require_admin()
    return db.fetch_all(
        """SELECT u.UserID, u.Name, u.Email, u.Phone, u.Role, u.IsVIP, u.CreatedAt,
                  COUNT(v.VehicleID) AS VehicleCount
           FROM Users u
           LEFT JOIN Vehicles v ON u.UserID=v.UserID
           GROUP BY u.UserID
           ORDER BY u.CreatedAt DESC"""
    )


def get_user_detail(user_id: int) -> dict:
    require_admin()
    user     = db.get_user_by_id(user_id)
    vehicles = db.get_vehicles_by_user(user_id)
    bookings = db.get_bookings_by_user(user_id)
    history  = db.get_history_by_user(user_id)
    return {
        "user":     dict(user) if user else {},
        "vehicles": vehicles,
        "bookings": bookings,
        "history":  history,
    }


def toggle_vip(user_id: int) -> tuple[bool, str]:
    require_admin()
    user = db.get_user_by_id(user_id)
    if not user:
        return False, "User not found."
    new_val = 0 if user["IsVIP"] else 1
    db.execute_query("UPDATE Users SET IsVIP=? WHERE UserID=?", (new_val, user_id))
    status = "granted" if new_val else "revoked"
    return True, f"VIP status {status} for {user['Name']}."


def delete_user(user_id: int) -> tuple[bool, str]:
    require_admin()
    user = db.get_user_by_id(user_id)
    if not user:
        return False, "User not found."
    if user["Role"] == "admin":
        return False, "Cannot delete admin accounts."
    db.execute_query("DELETE FROM Users WHERE UserID=?", (user_id,))
    return True, f"User '{user['Name']}' deleted."


def search_users(query: str) -> list:
    require_admin()
    q = f"%{query}%"
    return db.fetch_all(
        "SELECT * FROM Users WHERE Name LIKE ? OR Email LIKE ? OR Phone LIKE ?",
        (q, q, q)
    )


# ---------------------------------------------------------------------------
# Station management (delegates to station.py)
# ---------------------------------------------------------------------------
def add_station(name: str, address: str, lat: float, lon: float,
                distance: float, total: int, fast: int, slow: int,
                price: float, rating: float) -> tuple[bool, str]:
    require_admin()
    return st.admin_add_station(name, address, lat, lon, distance,
                                total, fast, slow, price, rating)


def update_station(station_id: int, **kwargs) -> tuple[bool, str]:
    require_admin()
    return st.admin_update_station(station_id, **kwargs)


def remove_station(station_id: int) -> tuple[bool, str]:
    require_admin()
    return st.admin_remove_station(station_id)


def get_stations_overview() -> list:
    require_admin()
    stations = st.get_all_stations(active_only=False)
    overview = []
    for s in stations:
        util = st.get_station_utilisation(s["StationID"])
        overview.append({**s, **util})
    return overview


# ---------------------------------------------------------------------------
# Booking management
# ---------------------------------------------------------------------------
def get_all_bookings(status_filter: str | None = None) -> list:
    require_admin()
    bookings = db.get_all_bookings_admin()
    if status_filter and status_filter != "All":
        bookings = [b for b in bookings if b["Status"] == status_filter]
    return bookings


def force_complete_booking(booking_id: int) -> tuple[bool, str]:
    require_admin()
    import booking as bk
    return bk.complete_charging(booking_id)


def force_cancel_booking(booking_id: int) -> tuple[bool, str]:
    require_admin()
    booking = db.fetch_one("SELECT * FROM Bookings WHERE BookingID=?", (booking_id,))
    if not booking:
        return False, "Booking not found."
    if booking["Status"] in ("Completed", "Cancelled"):
        return False, "Booking already closed."
    if booking["Status"] == "Active":
        st.increment_charger(booking["StationID"], booking["ChargerType"])
    db.execute_query(
        "UPDATE Bookings SET Status='Cancelled' WHERE BookingID=?", (booking_id,)
    )
    db.add_notification(
        booking["UserID"],
        f"Your booking #{booking_id} was cancelled by admin."
    )
    return True, f"Booking #{booking_id} force-cancelled."


def search_bookings(query: str) -> list:
    require_admin()
    # Try numeric ID first
    try:
        bid = int(query)
        result = db.fetch_one(
            """SELECT b.*, u.Name AS UserName, s.StationName, v.VehicleNumber
               FROM Bookings b
               JOIN Users u    ON b.UserID=u.UserID
               JOIN Stations s ON b.StationID=s.StationID
               JOIN Vehicles v ON b.VehicleID=v.VehicleID
               WHERE b.BookingID=?""",
            (bid,)
        )
        return [dict(result)] if result else []
    except ValueError:
        pass
    # Search by user name
    q = f"%{query}%"
    return db.fetch_all(
        """SELECT b.*, u.Name AS UserName, s.StationName, v.VehicleNumber
           FROM Bookings b
           JOIN Users u    ON b.UserID=u.UserID
           JOIN Stations s ON b.StationID=s.StationID
           JOIN Vehicles v ON b.VehicleID=v.VehicleID
           WHERE u.Name LIKE ? OR u.Email LIKE ?
           ORDER BY b.BookingTime DESC""",
        (q, q)
    )


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def generate_booking_report(period: str = "today") -> list:
    require_admin()
    return analytics.get_booking_report(period)


def generate_revenue_report_data(period: str = "monthly") -> list:
    require_admin()
    return analytics.get_revenue_report(period)


def export_revenue_pdf(period: str = "monthly") -> tuple[bool, str]:
    require_admin()
    return pay.export_revenue_report(period)


def generate_utilisation_report() -> list:
    require_admin()
    return analytics.get_station_utilisation_report()


def generate_user_activity_report() -> list:
    require_admin()
    return analytics.get_user_activity_report()


# ---------------------------------------------------------------------------
# Monitoring helpers
# ---------------------------------------------------------------------------
def get_active_sessions() -> list:
    """Return all currently active charging sessions with details."""
    require_admin()
    return db.fetch_all(
        """SELECT b.BookingID, u.Name, u.Phone,
                  s.StationName, b.SlotNumber, b.ChargerType,
                  b.ChargingStart, b.EstimatedTime, b.BatteryBefore, b.BatteryAfter
           FROM Bookings b
           JOIN Users u    ON b.UserID=u.UserID
           JOIN Stations s ON b.StationID=s.StationID
           WHERE b.Status='Active'
           ORDER BY b.ChargingStart DESC"""
    )


def get_waiting_queue_status() -> list:
    """Return all waiting bookings."""
    require_admin()
    return db.fetch_all(
        """SELECT b.BookingID, u.Name, s.StationName,
                  b.ChargerType, b.BookingTime, b.EstimatedTime
           FROM Bookings b
           JOIN Users u    ON b.UserID=u.UserID
           JOIN Stations s ON b.StationID=s.StationID
           WHERE b.Status='Waiting'
           ORDER BY b.BookingTime ASC"""
    )


def send_notification_to_all(message: str) -> int:
    """Broadcast a notification to all regular users. Returns count sent."""
    require_admin()
    users = db.fetch_all("SELECT UserID FROM Users WHERE Role='user'")
    for u in users:
        db.add_notification(u["UserID"], message)
    return len(users)


def send_notification_to_user(user_id: int, message: str) -> tuple[bool, str]:
    require_admin()
    user = db.get_user_by_id(user_id)
    if not user:
        return False, "User not found."
    db.add_notification(user_id, message)
    return True, f"Notification sent to {user['Name']}."
