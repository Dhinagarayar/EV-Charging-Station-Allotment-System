"""
Instantiate every page inside a real CTk window to catch widget errors.
Each page is built, held for 200ms, then destroyed.
"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

import database
database.initialise_db()

# Seed a demo user session so dashboard pages have data
import auth
auth.login_user("admin@evcharge.com", "Admin@123")
ok, msg, user = auth.login_user("admin@evcharge.com", "Admin@123")
if ok:
    auth.start_session(user)

import database as db
# Ensure at least one vehicle exists for user 1
vehicles = db.get_vehicles_by_user(1)

errors = {}

def nav(*a, **kw):
    pass  # dummy navigate

root = ctk.CTk()
root.geometry("1280x780")
root.withdraw()

PAGES = [
    ("LoginPage",           "ui.login",          "LoginPage",          [], {}),
    ("RegisterPage",        "ui.register",        "RegisterPage",       [], {}),
    ("StationsPage",        "ui.stations",        "StationsPage",       [], {}),
    ("HomePanel",           "ui.dashboard",       "HomePanel",          [], {}),
    ("BookingsPanel",       "ui.dashboard",       "BookingsPanel",      [], {}),
    ("ProfilePanel",        "ui.dashboard",       "ProfilePanel",       [], {}),
    ("HistoryPage",         "ui.history",         "HistoryPage",        [], {}),
    ("AdminOverviewPanel",  "ui.admin_dashboard", "AdminOverviewPanel", [], {}),
    ("AdminStationsPanel",  "ui.admin_dashboard", "AdminStationsPanel", [], {}),
    ("AdminUsersPanel",     "ui.admin_dashboard", "AdminUsersPanel",    [], {}),
    ("AdminBookingsPanel",  "ui.admin_dashboard", "AdminBookingsPanel", [], {}),
    ("AdminRevenuePanel",   "ui.admin_dashboard", "AdminRevenuePanel",  [], {}),
]

for name, mod_path, cls_name, args, kwargs in PAGES:
    try:
        mod = __import__(mod_path, fromlist=[cls_name])
        cls = getattr(mod, cls_name)
        # Pages that take (parent, navigate)
        if cls_name in ("AdminOverviewPanel", "AdminStationsPanel",
                        "AdminUsersPanel", "AdminBookingsPanel", "AdminRevenuePanel"):
            frame = cls(root)
        else:
            frame = cls(root, nav, *args, **kwargs)
        root.update()
        frame.destroy()
        print(f"  [OK] {name}")
    except Exception as e:
        errors[name] = traceback.format_exc()
        print(f"  [FAIL] {name}: {e}")

# BookingPage needs a station_id
try:
    from ui.booking_ui import BookingPage
    stations = db.get_all_stations()
    sid = stations[0]["StationID"] if stations else 1
    frame = BookingPage(root, nav, station_id=sid)
    root.update()
    frame.destroy()
    print("  [OK] BookingPage")
except Exception as e:
    errors["BookingPage"] = traceback.format_exc()
    print(f"  [FAIL] BookingPage: {e}")

root.destroy()

if errors:
    print("\n=== FULL TRACEBACKS ===")
    for name, tb in errors.items():
        print(f"\n--- {name} ---\n{tb}")
    sys.exit(1)
else:
    print("\nAll pages instantiate correctly!")
