"""
database.py - SQLite Database Manager
EV Charging Station Allotment System
Handles all database connections, schema creation, and seed data.
"""
from __future__ import annotations

import sqlite3
import os
import hashlib
from datetime import datetime

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "ev_charging.db")


def get_connection() -> sqlite3.Connection:
    """Return a thread-safe SQLite connection with row-factory set."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row          # access columns by name
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS Users (
    UserID       INTEGER PRIMARY KEY AUTOINCREMENT,
    Name         TEXT    NOT NULL,
    Email        TEXT    NOT NULL UNIQUE,
    Phone        TEXT    NOT NULL,
    Password     TEXT    NOT NULL,   -- bcrypt / sha256 hash
    Role         TEXT    NOT NULL DEFAULT 'user',  -- 'user' | 'admin'
    IsVIP        INTEGER NOT NULL DEFAULT 0,
    CreatedAt    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS Vehicles (
    VehicleID      INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID         INTEGER NOT NULL,
    VehicleNumber  TEXT    NOT NULL UNIQUE,
    VehicleType    TEXT    NOT NULL,   -- 'Two-Wheeler' | 'Four-Wheeler' | 'Bus' | 'Truck'
    BatteryCapacity REAL   NOT NULL,  -- kWh
    FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Stations (
    StationID         INTEGER PRIMARY KEY AUTOINCREMENT,
    StationName       TEXT    NOT NULL,
    Address           TEXT    NOT NULL,
    Latitude          REAL    NOT NULL DEFAULT 0.0,
    Longitude         REAL    NOT NULL DEFAULT 0.0,
    Distance          REAL    NOT NULL DEFAULT 0.0,   -- km from city centre
    TotalChargers     INTEGER NOT NULL DEFAULT 0,
    ChargersAvailable INTEGER NOT NULL DEFAULT 0,
    FastChargers      INTEGER NOT NULL DEFAULT 0,
    SlowChargers      INTEGER NOT NULL DEFAULT 0,
    PricePerkWh       REAL    NOT NULL DEFAULT 8.0,
    Rating            REAL    NOT NULL DEFAULT 4.0,
    IsActive          INTEGER NOT NULL DEFAULT 1,
    ImagePath         TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS Bookings (
    BookingID     INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID        INTEGER NOT NULL,
    StationID     INTEGER NOT NULL,
    VehicleID     INTEGER NOT NULL,
    SlotNumber    INTEGER NOT NULL DEFAULT 1,
    ChargerType   TEXT    NOT NULL DEFAULT 'Slow',  -- 'Fast' | 'Slow'
    BookingTime   TEXT    NOT NULL DEFAULT (datetime('now')),
    SlotDate      TEXT    DEFAULT NULL,
    SlotTime      TEXT    DEFAULT NULL,
    ChargingStart TEXT    DEFAULT NULL,
    ChargingEnd   TEXT    DEFAULT NULL,
    Status        TEXT    NOT NULL DEFAULT 'Pending',
    -- 'Pending' | 'Active' | 'Completed' | 'Cancelled' | 'Waiting'
    EstimatedTime REAL    DEFAULT 0.0,   -- hours
    EstimatedCost REAL    DEFAULT 0.0,
    BatteryBefore REAL    DEFAULT 0.0,
    BatteryAfter  REAL    DEFAULT 100.0,
    FOREIGN KEY (UserID)    REFERENCES Users(UserID)    ON DELETE CASCADE,
    FOREIGN KEY (StationID) REFERENCES Stations(StationID),
    FOREIGN KEY (VehicleID) REFERENCES Vehicles(VehicleID)
);

CREATE TABLE IF NOT EXISTS Payments (
    PaymentID     INTEGER PRIMARY KEY AUTOINCREMENT,
    BookingID     INTEGER NOT NULL UNIQUE,
    Amount        REAL    NOT NULL DEFAULT 0.0,
    GST           REAL    NOT NULL DEFAULT 0.0,
    TotalAmount   REAL    NOT NULL DEFAULT 0.0,
    PaymentMode   TEXT    NOT NULL DEFAULT 'UPI',
    -- 'UPI' | 'Card' | 'Net Banking' | 'Wallet' | 'Cash'
    PaymentStatus TEXT    NOT NULL DEFAULT 'Pending',
    -- 'Pending' | 'Paid' | 'Failed' | 'Refunded'
    PaidAt        TEXT    DEFAULT NULL,
    FOREIGN KEY (BookingID) REFERENCES Bookings(BookingID)
);

CREATE TABLE IF NOT EXISTS ChargingHistory (
    HistoryID      INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID         INTEGER NOT NULL,
    StationID      INTEGER NOT NULL,
    BookingID      INTEGER NOT NULL,
    EnergyConsumed REAL    NOT NULL DEFAULT 0.0,   -- kWh
    Cost           REAL    NOT NULL DEFAULT 0.0,
    Date           TEXT    NOT NULL DEFAULT (datetime('now')),
    Duration       REAL    NOT NULL DEFAULT 0.0,   -- hours
    FOREIGN KEY (UserID)    REFERENCES Users(UserID),
    FOREIGN KEY (StationID) REFERENCES Stations(StationID),
    FOREIGN KEY (BookingID) REFERENCES Bookings(BookingID)
);

CREATE TABLE IF NOT EXISTS Notifications (
    NotifID   INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID    INTEGER NOT NULL,
    Message   TEXT    NOT NULL,
    IsRead    INTEGER NOT NULL DEFAULT 0,
    CreatedAt TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE CASCADE
);

-- Indexes for fast lookup (hash-table-like O(1) avg)
CREATE INDEX IF NOT EXISTS idx_users_email     ON Users(Email);
CREATE INDEX IF NOT EXISTS idx_vehicles_user   ON Vehicles(UserID);
CREATE INDEX IF NOT EXISTS idx_bookings_user   ON Bookings(UserID);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON Bookings(Status);
CREATE INDEX IF NOT EXISTS idx_payments_booking ON Payments(BookingID);
CREATE INDEX IF NOT EXISTS idx_history_user    ON ChargingHistory(UserID);
"""


# ---------------------------------------------------------------------------
# Seed data – demo stations and admin account
# ---------------------------------------------------------------------------
SEED_STATIONS = [
    ("GreenCharge Hub - MG Road",      "MG Road, Bengaluru",       12.9716, 77.5946, 3.2,  10, 8, 4, 6, 9.5,  4.8),
    ("EV Fast Stop - Koramangala",     "Koramangala, Bengaluru",   12.9279, 77.6271, 5.1,  8,  5, 3, 5, 8.0,  4.5),
    ("PowerPit - Whitefield",          "Whitefield, Bengaluru",    12.9698, 77.7500, 14.0, 12, 9, 6, 6, 7.5,  4.7),
    ("VoltZone - Electronic City",     "Electronic City, Bengaluru",12.8391,77.6786, 18.5, 6,  3, 2, 4, 6.5,  4.3),
    ("ChargePoint - Indiranagar",      "Indiranagar, Bengaluru",   12.9784, 77.6408, 7.3,  10, 7, 5, 5, 10.0, 4.6),
    ("EcoPower Station - HSR Layout",  "HSR Layout, Bengaluru",    12.9121, 77.6446, 9.8,  8,  6, 4, 4, 8.5,  4.4),
    ("TurboCharge - Hebbal",           "Hebbal, Bengaluru",        13.0358, 77.5972, 11.2, 7,  4, 3, 4, 9.0,  4.2),
    ("Spark EV Hub - Marathahalli",    "Marathahalli, Bengaluru",  12.9559, 77.7008, 12.0, 9,  7, 4, 5, 7.0,  4.5),
]

def _hash_password(pwd: str) -> str:
    """SHA-256 password hash (bcrypt used at runtime via auth.py)."""
    return hashlib.sha256(pwd.encode()).hexdigest()


def initialise_db() -> None:
    """Create schema and seed initial data if tables are empty."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    cur  = conn.cursor()

    # Create all tables
    cur.executescript(SCHEMA_SQL)

    # Migration: add SlotDate / SlotTime if upgrading an existing DB
    cols = [r[1] for r in cur.execute("PRAGMA table_info(Bookings)").fetchall()]
    if "SlotDate" not in cols:
        cur.execute("ALTER TABLE Bookings ADD COLUMN SlotDate TEXT DEFAULT NULL")
    if "SlotTime" not in cols:
        cur.execute("ALTER TABLE Bookings ADD COLUMN SlotTime TEXT DEFAULT NULL")
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_bookings_date ON Bookings(SlotDate)"
    )
    conn.commit()

    # Seed admin user
    cur.execute("SELECT COUNT(*) FROM Users WHERE Role='admin'")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO Users (Name, Email, Phone, Password, Role, IsVIP) VALUES (?,?,?,?,?,?)",
            ("Admin", "admin@evcharge.com", "9999999999",
             _hash_password("Admin@123"), "admin", 1)
        )

    # Seed stations
    cur.execute("SELECT COUNT(*) FROM Stations")
    if cur.fetchone()[0] == 0:
        for s in SEED_STATIONS:
            cur.execute(
                """INSERT INTO Stations
                   (StationName, Address, Latitude, Longitude, Distance,
                    TotalChargers, ChargersAvailable, FastChargers, SlowChargers,
                    PricePerkWh, Rating)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""", s
            )

    conn.commit()
    conn.close()
    print("[DB] Database initialised at:", DB_PATH)


# ---------------------------------------------------------------------------
# Generic CRUD helpers used across the app
# ---------------------------------------------------------------------------
def fetch_all(query: str, params: tuple = ()) -> list:
    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def fetch_one(query: str, params: tuple = ()) -> dict | None:
    conn = get_connection()
    row  = conn.execute(query, params).fetchone()
    conn.close()
    return dict(row) if row else None


def execute_query(query: str, params: tuple = ()) -> int:
    """Execute INSERT/UPDATE/DELETE; returns lastrowid or rowcount."""
    conn = get_connection()
    cur  = conn.execute(query, params)
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id


def execute_many(query: str, data: list) -> None:
    conn = get_connection()
    conn.executemany(query, data)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Convenience domain queries
# ---------------------------------------------------------------------------
def get_user_by_email(email: str) -> dict | None:
    return fetch_one("SELECT * FROM Users WHERE Email=?", (email,))


def get_user_by_id(uid: int) -> dict | None:
    return fetch_one("SELECT * FROM Users WHERE UserID=?", (uid,))


def get_vehicles_by_user(uid: int) -> list:
    return fetch_all("SELECT * FROM Vehicles WHERE UserID=?", (uid,))


def get_all_stations(active_only: bool = True) -> list:
    if active_only:
        return fetch_all("SELECT * FROM Stations WHERE IsActive=1")
    return fetch_all("SELECT * FROM Stations")


def get_station_by_id(sid: int) -> dict | None:
    return fetch_one("SELECT * FROM Stations WHERE StationID=?", (sid,))


def get_bookings_by_user(uid: int) -> list:
    return fetch_all(
        """SELECT b.*, s.StationName, v.VehicleNumber
           FROM Bookings b
           JOIN Stations s ON b.StationID=s.StationID
           JOIN Vehicles v ON b.VehicleID=v.VehicleID
           WHERE b.UserID=?
           ORDER BY b.BookingTime DESC""",
        (uid,)
    )


def get_active_booking(uid: int) -> dict | None:
    return fetch_one(
        "SELECT * FROM Bookings WHERE UserID=? AND Status IN ('Active','Pending','Waiting')",
        (uid,)
    )


def get_history_by_user(uid: int) -> list:
    return fetch_all(
        """SELECT h.*, s.StationName
           FROM ChargingHistory h
           JOIN Stations s ON h.StationID=s.StationID
           WHERE h.UserID=?
           ORDER BY h.Date DESC""",
        (uid,)
    )


def get_payment_by_booking(bid: int) -> dict | None:
    return fetch_one("SELECT * FROM Payments WHERE BookingID=?", (bid,))


def get_all_bookings_admin() -> list:
    return fetch_all(
        """SELECT b.*, u.Name AS UserName, s.StationName, v.VehicleNumber
           FROM Bookings b
           JOIN Users u    ON b.UserID=u.UserID
           JOIN Stations s ON b.StationID=s.StationID
           JOIN Vehicles v ON b.VehicleID=v.VehicleID
           ORDER BY b.BookingTime DESC"""
    )


def get_revenue_summary() -> dict:
    row = fetch_one(
        """SELECT
               SUM(TotalAmount) AS TotalRevenue,
               COUNT(*)         AS TotalPayments,
               AVG(TotalAmount) AS AvgPayment
           FROM Payments WHERE PaymentStatus='Paid'"""
    )
    return row or {}


def add_notification(uid: int, message: str) -> None:
    execute_query(
        "INSERT INTO Notifications (UserID, Message) VALUES (?,?)",
        (uid, message)
    )


def get_notifications(uid: int) -> list:
    return fetch_all(
        "SELECT * FROM Notifications WHERE UserID=? ORDER BY CreatedAt DESC LIMIT 20",
        (uid,)
    )


def mark_notifications_read(uid: int) -> None:
    execute_query("UPDATE Notifications SET IsRead=1 WHERE UserID=?", (uid,))


def get_booked_slots(station_id: int, slot_date: str, charger_type: str) -> list:
    """Return list of already-booked SlotTime strings for a station/date/charger."""
    rows = fetch_all(
        """SELECT SlotTime FROM Bookings
           WHERE StationID=? AND SlotDate=? AND ChargerType=?
             AND Status NOT IN ('Cancelled','Completed')
             AND SlotTime IS NOT NULL""",
        (station_id, slot_date, charger_type)
    )
    return [r["SlotTime"] for r in rows]


# Run initialisation when imported directly
if __name__ == "__main__":
    initialise_db()
