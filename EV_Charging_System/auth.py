"""
auth.py - Authentication & User Management
EV Charging Station Allotment System

Handles:
  - User registration with validation
  - Login with SHA-256 password hashing
  - Password strength check
  - Session management (simple in-memory)
  - Profile update
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
import database as db
from models.dsa import user_cache


# ---------------------------------------------------------------------------
# Password hashing (SHA-256; bcrypt optional if installed)
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Return SHA-256 hex digest of password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain: str, hashed: str) -> bool:
    return hash_password(plain) == hashed


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def is_valid_email(email: str) -> bool:
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    return bool(re.match(pattern, email.strip()))


def is_valid_phone(phone: str) -> bool:
    return bool(re.match(r"^\d{10}$", phone.strip()))


def is_strong_password(password: str) -> tuple[bool, str]:
    """
    Returns (True, '') if strong, else (False, reason).
    Rules: min 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special char.
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password):
        return False, "Password must contain at least one special character."
    return True, ""


def is_valid_vehicle_number(number: str) -> bool:
    """Basic Indian vehicle number format: AA00AA0000."""
    pattern = r"^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$"
    return bool(re.match(pattern, number.upper().replace(" ", "")))


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
def register_user(name: str, email: str, phone: str, password: str,
                  confirm_password: str, vehicle_number: str,
                  vehicle_type: str, battery_capacity: float) -> tuple[bool, str]:
    """
    Register a new user and their vehicle.
    Returns (success: bool, message: str).
    """
    # Basic field checks
    if not all([name, email, phone, password, confirm_password, vehicle_number]):
        return False, "All fields are required."

    name = name.strip()
    email = email.strip().lower()
    phone = phone.strip()
    vehicle_number = vehicle_number.strip().upper().replace(" ", "")

    if not is_valid_email(email):
        return False, "Invalid email address."

    if not is_valid_phone(phone):
        return False, "Phone must be a 10-digit number."

    strong, reason = is_strong_password(password)
    if not strong:
        return False, reason

    if password != confirm_password:
        return False, "Passwords do not match."

    if not is_valid_vehicle_number(vehicle_number):
        return False, "Invalid vehicle number format (e.g. KA01AB1234)."

    if battery_capacity <= 0 or battery_capacity > 200:
        return False, "Battery capacity must be between 1 and 200 kWh."

    # Duplicate checks
    if db.get_user_by_email(email):
        return False, "An account with this email already exists."

    existing_vehicle = db.fetch_one(
        "SELECT VehicleID FROM Vehicles WHERE VehicleNumber=?", (vehicle_number,)
    )
    if existing_vehicle:
        return False, "This vehicle number is already registered."

    # Insert user
    try:
        hashed = hash_password(password)
        uid = db.execute_query(
            "INSERT INTO Users (Name, Email, Phone, Password, Role) VALUES (?,?,?,?,?)",
            (name, email, phone, hashed, "user")
        )

        # Insert vehicle
        db.execute_query(
            "INSERT INTO Vehicles (UserID, VehicleNumber, VehicleType, BatteryCapacity) VALUES (?,?,?,?)",
            (uid, vehicle_number, vehicle_type, battery_capacity)
        )

        db.add_notification(uid, f"Welcome to EV Charge, {name}! Your account has been created.")
        return True, f"Registration successful! Welcome, {name}."

    except Exception as e:
        return False, f"Registration failed: {str(e)}"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
def login_user(email: str, password: str) -> tuple[bool, str, dict | None]:
    """
    Authenticate a user.
    Returns (success, message, user_dict | None).
    """
    if not email or not password:
        return False, "Email and password are required.", None

    email = email.strip().lower()
    user  = db.get_user_by_email(email)

    if not user:
        return False, "No account found with this email.", None

    if not verify_password(password, user["Password"]):
        return False, "Incorrect password.", None

    # Cache user in hash table for fast lookups
    user_cache.insert(user["UserID"], user)

    return True, f"Welcome back, {user['Name']}!", dict(user)


# ---------------------------------------------------------------------------
# Session (in-memory; single user per session)
# ---------------------------------------------------------------------------
_current_session: dict | None = None


def start_session(user: dict) -> None:
    global _current_session
    _current_session = {
        "user": user,
        "login_time": datetime.now().isoformat(),
    }


def end_session() -> None:
    global _current_session
    _current_session = None


def get_current_user() -> dict | None:
    if _current_session:
        return _current_session.get("user")
    return None


def is_logged_in() -> bool:
    return _current_session is not None


def is_admin() -> bool:
    user = get_current_user()
    return user is not None and user.get("Role") == "admin"


def refresh_current_user() -> None:
    """Reload user data from DB into session (after profile update)."""
    global _current_session
    if _current_session:
        uid  = _current_session["user"]["UserID"]
        user = db.get_user_by_id(uid)
        if user:
            _current_session["user"] = dict(user)
            user_cache.insert(uid, dict(user))


# ---------------------------------------------------------------------------
# Profile management
# ---------------------------------------------------------------------------
def update_profile(uid: int, name: str, phone: str) -> tuple[bool, str]:
    if not name or not phone:
        return False, "Name and phone are required."
    if not is_valid_phone(phone):
        return False, "Phone must be a 10-digit number."
    try:
        db.execute_query(
            "UPDATE Users SET Name=?, Phone=? WHERE UserID=?",
            (name.strip(), phone.strip(), uid)
        )
        refresh_current_user()
        return True, "Profile updated successfully."
    except Exception as e:
        return False, str(e)


def change_password(uid: int, old_pwd: str, new_pwd: str,
                    confirm_pwd: str) -> tuple[bool, str]:
    user = db.get_user_by_id(uid)
    if not user:
        return False, "User not found."
    if not verify_password(old_pwd, user["Password"]):
        return False, "Current password is incorrect."
    strong, reason = is_strong_password(new_pwd)
    if not strong:
        return False, reason
    if new_pwd != confirm_pwd:
        return False, "New passwords do not match."
    try:
        db.execute_query(
            "UPDATE Users SET Password=? WHERE UserID=?",
            (hash_password(new_pwd), uid)
        )
        return True, "Password changed successfully."
    except Exception as e:
        return False, str(e)


def add_vehicle(uid: int, vehicle_number: str, vehicle_type: str,
                battery_capacity: float) -> tuple[bool, str]:
    vehicle_number = vehicle_number.strip().upper().replace(" ", "")
    if not is_valid_vehicle_number(vehicle_number):
        return False, "Invalid vehicle number format."
    if battery_capacity <= 0:
        return False, "Invalid battery capacity."
    existing = db.fetch_one(
        "SELECT VehicleID FROM Vehicles WHERE VehicleNumber=?", (vehicle_number,)
    )
    if existing:
        return False, "Vehicle number already registered."
    try:
        db.execute_query(
            "INSERT INTO Vehicles (UserID, VehicleNumber, VehicleType, BatteryCapacity) VALUES (?,?,?,?)",
            (uid, vehicle_number, vehicle_type, battery_capacity)
        )
        return True, "Vehicle added successfully."
    except Exception as e:
        return False, str(e)


def get_user_vehicles(uid: int) -> list:
    return db.get_vehicles_by_user(uid)


def forgot_password_reset(email: str, new_pwd: str, confirm_pwd: str) -> tuple[bool, str]:
    """Simple reset (no OTP in offline desktop app)."""
    user = db.get_user_by_email(email.strip().lower())
    if not user:
        return False, "No account found with this email."
    strong, reason = is_strong_password(new_pwd)
    if not strong:
        return False, reason
    if new_pwd != confirm_pwd:
        return False, "Passwords do not match."
    db.execute_query(
        "UPDATE Users SET Password=? WHERE UserID=?",
        (hash_password(new_pwd), user["UserID"])
    )
    return True, "Password reset successful. You can now log in."
