"""
booking.py - Slot Allocation & Booking Logic
EV Charging Station Allotment System

DSA used:
  - PriorityQueue (heapq) : emergency / low-battery priority
  - WaitingQueue  (deque) : FIFO waiting list when no slot available
  - Stack                 : undo cancellation
  - HashTable             : fast booking cache lookup
  - BinarySearch          : search booking by ID
"""
from __future__ import annotations

from datetime import datetime, timedelta
import database as db
import station as st
from models.dsa import (
    priority_queue, waiting_queue,
    cancellation_stack, booking_cache, BinarySearch
)
from auth import get_current_user


# ---------------------------------------------------------------------------
# Charger power constants (kW)
# ---------------------------------------------------------------------------
CHARGER_POWER = {
    "Fast": 50.0,   # DC fast charger 50 kW
    "Slow": 7.4,    # AC slow charger 7.4 kW
}

GST_RATE = 0.18    # 18 % GST


# ---------------------------------------------------------------------------
# Estimation helpers
# ---------------------------------------------------------------------------
def estimate_charging_time(battery_capacity_kwh: float,
                           current_pct: float, target_pct: float,
                           charger_type: str = "Slow") -> float:
    """
    Charging Time (hours) = (Capacity × Required%) / Charger Power
    """
    required_kwh = battery_capacity_kwh * (target_pct - current_pct) / 100.0
    if required_kwh <= 0:
        return 0.0
    power = CHARGER_POWER.get(charger_type, 7.4)
    return round(required_kwh / power, 2)


def estimate_cost(battery_capacity_kwh: float,
                  current_pct: float, target_pct: float,
                  price_per_kwh: float) -> tuple[float, float, float]:
    """
    Returns (energy_kwh, base_cost, total_cost_with_gst).
    """
    energy = battery_capacity_kwh * (target_pct - current_pct) / 100.0
    if energy <= 0:
        return 0.0, 0.0, 0.0
    base_cost  = round(energy * price_per_kwh, 2)
    gst        = round(base_cost * GST_RATE, 2)
    total_cost = round(base_cost + gst, 2)
    return round(energy, 3), base_cost, total_cost


def estimate_waiting_time(station_id: int) -> float:
    """
    AI-heuristic: average charging time of active sessions at station.
    Returns estimated wait in hours.
    """
    active = db.fetch_all(
        "SELECT EstimatedTime FROM Bookings WHERE StationID=? AND Status='Active'",
        (station_id,)
    )
    if not active:
        return 0.0
    avg = sum(r["EstimatedTime"] for r in active) / len(active)
    return round(avg, 2)


# ---------------------------------------------------------------------------
# Priority determination
# ---------------------------------------------------------------------------
def get_booking_priority(battery_pct: float,
                         is_emergency: bool = False,
                         is_vip: bool = False) -> int:
    from models.dsa import PriorityQueue
    return PriorityQueue.calculate_priority(battery_pct, is_emergency, is_vip)


# ---------------------------------------------------------------------------
# Core booking function
# ---------------------------------------------------------------------------
def book_slot(user_id: int, station_id: int, vehicle_id: int,
              charger_type: str, battery_before: float,
              target_pct: float = 100.0,
              is_emergency: bool = False,
              slot_date: str | None = None,
              slot_time: str | None = None) -> tuple[bool, str, dict | None]:
    """
    Attempt to book a charging slot.
    Uses DSA Priority Queue for ordering and Waiting Queue if no slot.
    Returns (success, message, booking_dict | None).
    """
    # Validation
    if not user_id or not station_id or not vehicle_id:
        return False, "Invalid booking parameters.", None

    if battery_before < 0 or battery_before >= 100:
        return False, "Battery percentage must be between 0 and 99.", None

    if target_pct <= battery_before:
        return False, "Target charge must be higher than current charge.", None

    # Check one active booking rule
    active = db.get_active_booking(user_id)
    if active:
        return False, "You already have an active or pending booking.", None

    # Get station and vehicle details
    station = st.get_station(station_id)
    if not station:
        return False, "Station not found.", None

    vehicle = db.fetch_one(
        "SELECT * FROM Vehicles WHERE VehicleID=? AND UserID=?",
        (vehicle_id, user_id)
    )
    if not vehicle:
        return False, "Vehicle not found or does not belong to you.", None

    user = db.get_user_by_id(user_id)
    is_vip = bool(user.get("IsVIP", 0)) if user else False

    # Estimations
    est_time = estimate_charging_time(
        vehicle["BatteryCapacity"], battery_before, target_pct, charger_type
    )
    energy, base_cost, total_cost = estimate_cost(
        vehicle["BatteryCapacity"], battery_before, target_pct,
        station["PricePerkWh"]
    )

    # Priority enqueue for smart allocation
    vehicle_data = {
        "user_id":       user_id,
        "vehicle_id":    vehicle_id,
        "station_id":    station_id,
        "charger_type":  charger_type,
        "battery_pct":   battery_before,
        "is_emergency":  is_emergency,
        "is_vip":        is_vip,
        "est_time":      est_time,
        "est_cost":      total_cost,
        "energy":        energy,
        "target_pct":    target_pct,
        "battery_before": battery_before,
        "slot_date":   slot_date,
        "slot_time":   slot_time,
    }

    # Check slot availability
    avail_col = "FastChargers" if charger_type == "Fast" else "SlowChargers"
    if station.get(avail_col, 0) > 0 and station.get("ChargersAvailable", 0) > 0:
        # Slot available – assign via priority queue
        priority_queue.enqueue(vehicle_data)
        next_vehicle = priority_queue.dequeue()

        if next_vehicle:
            return _create_booking(next_vehicle, station, "Active")
    else:
        # No slot – add to waiting queue
        waiting_queue.enqueue(vehicle_data)
        wait_time = estimate_waiting_time(station_id)

        # Create a Waiting booking record
        success, msg, booking = _create_booking(vehicle_data, station, "Waiting")
        if success and booking:
            msg = (f"No charger available. Added to waiting queue. "
                   f"Estimated wait: {wait_time:.1f} hrs. "
                   f"Queue position: {waiting_queue.size()}")
            db.add_notification(
                user_id,
                f"You are in waiting queue at {station['StationName']}. "
                f"Est. wait: {wait_time:.1f} hrs."
            )
        return success, msg, booking

    return False, "Booking failed. Please try again.", None


def _create_booking(vehicle_data: dict, station: dict,
                    status: str) -> tuple[bool, str, dict | None]:
    """Insert booking record and update station availability."""
    try:
        # Reserve slot
        if status == "Active":
            st.decrement_charger(station["StationID"], vehicle_data["charger_type"])
            charging_start = datetime.now().isoformat()
        else:
            charging_start = None

        slot_date = vehicle_data.get("slot_date")
        slot_time = vehicle_data.get("slot_time")

        # Assign slot number (next available)
        slot_row = db.fetch_one(
            "SELECT MAX(SlotNumber) AS MaxSlot FROM Bookings WHERE StationID=? AND Status='Active'",
            (station["StationID"],)
        )
        slot_number = (slot_row["MaxSlot"] or 0) + 1

        booking_id = db.execute_query(
            """INSERT INTO Bookings
               (UserID, StationID, VehicleID, SlotNumber, ChargerType,
                BookingTime, SlotDate, SlotTime, ChargingStart, Status, EstimatedTime,
                EstimatedCost, BatteryBefore, BatteryAfter)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                vehicle_data["user_id"],
                station["StationID"],
                vehicle_data["vehicle_id"],
                slot_number,
                vehicle_data["charger_type"],
                datetime.now().isoformat(),
                slot_date,
                slot_time,
                charging_start,
                status,
                vehicle_data["est_time"],
                vehicle_data["est_cost"],
                vehicle_data["battery_before"],
                vehicle_data["target_pct"],
            )
        )

        # Create pending payment record
        gst = round(vehicle_data["est_cost"] / (1 + GST_RATE) * GST_RATE, 2)
        db.execute_query(
            """INSERT INTO Payments
               (BookingID, Amount, GST, TotalAmount, PaymentStatus)
               VALUES (?,?,?,?,?)""",
            (
                booking_id,
                round(vehicle_data["est_cost"] / (1 + GST_RATE), 2),
                gst,
                vehicle_data["est_cost"],
                "Pending",
            )
        )

        booking = db.fetch_one("SELECT * FROM Bookings WHERE BookingID=?", (booking_id,))
        if booking:
            booking_cache.insert(booking_id, dict(booking))

        db.add_notification(
            vehicle_data["user_id"],
            f"Booking #{booking_id} confirmed at {station['StationName']} "
            f"(Slot {slot_number}, {vehicle_data['charger_type']} charger). "
            f"Status: {status}."
        )

        msg = (f"Booking #{booking_id} confirmed! Slot {slot_number} "
               f"at {station['StationName']}. "
               f"Est. time: {vehicle_data['est_time']:.1f} hrs | "
               f"Est. cost: ₹{vehicle_data['est_cost']:.2f}")
        return True, msg, dict(booking)

    except Exception as e:
        return False, f"Booking error: {str(e)}", None


# ---------------------------------------------------------------------------
# Cancel booking (with undo stack)
# ---------------------------------------------------------------------------
def cancel_booking(booking_id: int, user_id: int) -> tuple[bool, str]:
    """Cancel a booking; push to undo stack."""
    booking = db.fetch_one(
        "SELECT * FROM Bookings WHERE BookingID=? AND UserID=?",
        (booking_id, user_id)
    )
    if not booking:
        return False, "Booking not found."
    if booking["Status"] in ("Completed", "Cancelled"):
        return False, "This booking cannot be cancelled."

    # Push to undo stack before cancelling
    cancellation_stack.push(dict(booking))

    # Remove from waiting queue if applicable
    if booking["Status"] == "Waiting":
        waiting_queue.remove_by_user(user_id)

    # Free charger if booking was active
    if booking["Status"] == "Active":
        st.increment_charger(booking["StationID"], booking["ChargerType"])
        # Process waiting queue
        _process_waiting_queue(booking["StationID"], booking["ChargerType"])

    db.execute_query(
        "UPDATE Bookings SET Status='Cancelled' WHERE BookingID=?", (booking_id,)
    )
    db.execute_query(
        "UPDATE Payments SET PaymentStatus='Refunded' WHERE BookingID=?", (booking_id,)
    )
    db.add_notification(user_id, f"Booking #{booking_id} has been cancelled.")
    return True, f"Booking #{booking_id} cancelled successfully."


def undo_cancellation(user_id: int) -> tuple[bool, str]:
    """
    Undo the last cancellation using the Stack.
    Re-books the slot if available.
    """
    booking = cancellation_stack.pop()
    if not booking:
        return False, "Nothing to undo."

    station = st.get_station(booking["StationID"])
    if not station:
        return False, "Station no longer available."

    # Try to re-activate
    avail_col = "FastChargers" if booking["ChargerType"] == "Fast" else "SlowChargers"
    if station.get(avail_col, 0) > 0:
        st.decrement_charger(booking["StationID"], booking["ChargerType"])
        status = "Active"
        charging_start = datetime.now().isoformat()
    else:
        status = "Waiting"
        charging_start = None

    db.execute_query(
        """UPDATE Bookings
           SET Status=?, ChargingStart=?
           WHERE BookingID=?""",
        (status, charging_start, booking["BookingID"])
    )
    db.execute_query(
        "UPDATE Payments SET PaymentStatus='Pending' WHERE BookingID=?",
        (booking["BookingID"],)
    )
    db.add_notification(
        user_id,
        f"Booking #{booking['BookingID']} has been restored (status: {status})."
    )
    return True, f"Booking #{booking['BookingID']} restored as {status}."


# ---------------------------------------------------------------------------
# Complete charging session
# ---------------------------------------------------------------------------
def complete_charging(booking_id: int, actual_energy: float | None = None) -> tuple[bool, str]:
    """
    Mark booking as complete, update history, free slot.
    """
    booking = db.fetch_one(
        ("SELECT b.*, v.BatteryCapacity, v.VehicleType "
         "FROM Bookings b "
         "JOIN Vehicles v ON b.VehicleID=v.VehicleID "
         "WHERE b.BookingID=?"),
        (booking_id,)
    )
    if not booking:
        return False, "Booking not found."
    if booking["Status"] != "Active":
        return False, "Booking is not currently active."

    now = datetime.now().isoformat()
    energy_used = actual_energy if actual_energy else (
        booking["BatteryCapacity"] *
        (booking["BatteryAfter"] - booking["BatteryBefore"]) / 100.0
    )

    station  = st.get_station(booking["StationID"])
    cost     = round(energy_used * station["PricePerkWh"], 2) if station else booking["EstimatedCost"]
    gst      = round(cost * GST_RATE, 2)
    total    = round(cost + gst, 2)

    # Update booking
    db.execute_query(
        "UPDATE Bookings SET Status='Completed', ChargingEnd=? WHERE BookingID=?",
        (now, booking_id)
    )

    # Update payment
    db.execute_query(
        """UPDATE Payments
           SET Amount=?, GST=?, TotalAmount=?, PaymentStatus='Paid', PaidAt=?
           WHERE BookingID=?""",
        (cost, gst, total, now, booking_id)
    )

    # Write charging history
    db.execute_query(
        """INSERT INTO ChargingHistory
           (UserID, StationID, BookingID, EnergyConsumed, Cost, Date, Duration)
           VALUES (?,?,?,?,?,?,?)""",
        (
            booking["UserID"], booking["StationID"], booking_id,
            round(energy_used, 3), total, now, booking["EstimatedTime"]
        )
    )

    # Free charger
    st.increment_charger(booking["StationID"], booking["ChargerType"])
    _process_waiting_queue(booking["StationID"], booking["ChargerType"])

    db.add_notification(
        booking["UserID"],
        f"Charging complete! Energy: {energy_used:.2f} kWh | Cost: ₹{total:.2f}"
    )
    return True, f"Charging complete. Energy: {energy_used:.2f} kWh | Total: ₹{total:.2f}"


# ---------------------------------------------------------------------------
# Waiting queue processor
# ---------------------------------------------------------------------------
def _process_waiting_queue(station_id: int, charger_type: str) -> None:
    """Assign next waiting vehicle when a slot becomes free."""
    if waiting_queue.is_empty():
        return

    # Find first matching in queue
    temp_items = waiting_queue.to_list()
    for item in temp_items:
        if item["station_id"] == station_id and item["charger_type"] == charger_type:
            waiting_queue.remove_by_user(item["user_id"])
            booking = db.fetch_one(
                "SELECT * FROM Bookings WHERE UserID=? AND StationID=? AND Status='Waiting'",
                (item["user_id"], station_id)
            )
            if booking:
                st.decrement_charger(station_id, charger_type)
                db.execute_query(
                    "UPDATE Bookings SET Status='Active', ChargingStart=? WHERE BookingID=?",
                    (datetime.now().isoformat(), booking["BookingID"])
                )
                db.add_notification(
                    item["user_id"],
                    f"Your charger is ready at station! Booking #{booking['BookingID']} is now Active."
                )
            return


# ---------------------------------------------------------------------------
# Lookup helpers
# ---------------------------------------------------------------------------
def get_booking(booking_id: int) -> dict | None:
    """Hash table O(1) lookup with DB fallback."""
    cached = booking_cache.get(booking_id)
    if cached:
        return cached
    booking = db.fetch_one("SELECT * FROM Bookings WHERE BookingID=?", (booking_id,))
    if booking:
        booking_cache.insert(booking_id, dict(booking))
    return booking


def get_user_bookings(user_id: int) -> list:
    return db.get_bookings_by_user(user_id)


def get_active_user_booking(user_id: int) -> dict | None:
    return db.get_active_booking(user_id)


def search_booking_by_id(booking_id: int, user_id: int) -> dict | None:
    """Binary search in user's sorted booking list."""
    bookings = sorted(
        db.fetch_all("SELECT * FROM Bookings WHERE UserID=?", (user_id,)),
        key=lambda x: x["BookingID"]
    )
    return BinarySearch.search_by_id(bookings, booking_id, key="BookingID")


def get_booked_time_slots(station_id: int, slot_date: str, charger_type: str) -> list:
    """Return list of booked time strings for a station/date/charger."""
    return db.get_booked_slots(station_id, slot_date, charger_type)


def get_charging_progress(booking_id: int) -> dict:
    """
    Simulate live charging progress for the UI.
    Returns current battery %, time elapsed, energy so far.
    """
    booking = get_booking(booking_id)
    if not booking or booking["Status"] != "Active":
        return {}

    if not booking["ChargingStart"]:
        return {}

    start = datetime.fromisoformat(booking["ChargingStart"])
    elapsed_hrs = (datetime.now() - start).total_seconds() / 3600

    power      = CHARGER_POWER.get(booking["ChargerType"], 7.4)
    vehicle    = db.fetch_one("SELECT * FROM Vehicles WHERE VehicleID=?",
                              (booking["VehicleID"],))
    if not vehicle:
        return {}

    capacity   = vehicle["BatteryCapacity"]
    energy_now = min(elapsed_hrs * power, capacity)
    added_pct  = min((energy_now / capacity) * 100, 100)
    current_pct = min(booking["BatteryBefore"] + added_pct, booking["BatteryAfter"])

    station    = st.get_station(booking["StationID"])
    price      = station["PricePerkWh"] if station else 8.0
    cost_now   = round(energy_now * price, 2)

    est_total_hrs = booking["EstimatedTime"] or 1
    remaining_hrs = max(est_total_hrs - elapsed_hrs, 0)

    return {
        "BookingID":       booking_id,
        "CurrentBattery":  round(current_pct, 1),
        "TargetBattery":   booking["BatteryAfter"],
        "EnergyConsumed":  round(energy_now, 3),
        "CurrentCost":     cost_now,
        "ElapsedHours":    round(elapsed_hrs, 2),
        "RemainingHours":  round(remaining_hrs, 2),
        "IsComplete":      current_pct >= booking["BatteryAfter"],
        "ChargerType":     booking["ChargerType"],
    }
