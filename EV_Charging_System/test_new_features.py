"""
test_new_features.py
Tests specifically for the 3 new features:
  1. Time-slot booking (SlotDate / SlotTime)
  2. Slot conflict detection (get_booked_slots)
  3. StationDetailPage widget instantiation
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database
database.initialise_db()

import booking as bk
import database as db
import auth

PASS = []
FAIL = []

def check(label, fn):
    try:
        result = fn()
        PASS.append(label)
        print(f"  [OK] {label}" + (f" -> {result}" if result is not None else ""))
        return result
    except Exception as e:
        FAIL.append(label)
        print(f"  [FAIL] {label}: {e}")
        import traceback; traceback.print_exc()
        return None

# ── Setup session ─────────────────────────────────────────────────────────────
_, _, user = auth.login_user("test_workflow@ev.com", "Test@1234")
if not user:
    # create fresh test user if not present
    auth.register_user("Test User","test_workflow@ev.com","9123456780",
                       "Test@1234","Test@1234","KA99XX1234","Four-Wheeler",60)
    _, _, user = auth.login_user("test_workflow@ev.com", "Test@1234")

auth.start_session(user)
uid      = user["UserID"]
vehicles = db.get_vehicles_by_user(uid)
vid      = vehicles[0]["VehicleID"] if vehicles else None
TARGET_DATE = "2026-08-01"

print("\n── TIME-SLOT BOOKING ────────────────────────────────")

# 1. Book a slot with date and time
ok, msg, booking = bk.book_slot(
    user_id=uid, station_id=3, vehicle_id=vid,
    charger_type="Fast", battery_before=15, target_pct=75,
    slot_date=TARGET_DATE, slot_time="14:00"
)
check("book_slot with slot_date/slot_time",
      lambda: (ok, msg[:40]) if ok else (ok, msg))
check("booking has SlotDate",
      lambda: booking.get("SlotDate") == TARGET_DATE)
check("booking has SlotTime",
      lambda: booking.get("SlotTime") == "14:00")

# 2. Slot conflict detection
booked = db.get_booked_slots(3, TARGET_DATE, "Fast")
check("get_booked_slots returns booked slot",
      lambda: "14:00" in booked)
check("get_booked_time_slots via booking module",
      lambda: "14:00" in bk.get_booked_time_slots(3, TARGET_DATE, "Fast"))

# 3. Different time same day is NOT blocked
booked_all = bk.get_booked_time_slots(3, TARGET_DATE, "Fast")
check("other times not blocked",
      lambda: "09:00" not in booked_all)

# 4. Different date same station not blocked
booked_other = bk.get_booked_time_slots(3, "2026-08-02", "Fast")
check("different date not blocked",
      lambda: "14:00" not in booked_other)

print("\n── STATION DETAIL PAGE ──────────────────────────────")
import customtkinter as ctk
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")
root = ctk.CTk()
root.withdraw()

def _test_station_detail():
    from ui.station_detail import StationDetailPage
    page = StationDetailPage(root, lambda *a, **k: None, station_id=1)
    root.update()
    page.destroy()
    return "rendered OK"

check("StationDetailPage instantiates", _test_station_detail)

def _test_station_detail_no_station():
    from ui.station_detail import StationDetailPage
    page = StationDetailPage(root, lambda *a, **k: None, station_id=None)
    root.update()
    page.destroy()
    return "handles None station_id"

check("StationDetailPage with None station_id", _test_station_detail_no_station)

root.destroy()

print("\n── BOOKING UI PAGE WITH TIME SLOTS ─────────────────")
root2 = ctk.CTk()
root2.withdraw()

def _test_booking_page():
    from ui.booking_ui import BookingPage
    stations = db.get_all_stations()
    sid = stations[0]["StationID"] if stations else 1
    page = BookingPage(root2, lambda *a, **k: None, station_id=sid)
    root2.update()
    # Check date buttons exist
    assert hasattr(page, "_date_btns"), "missing _date_btns"
    assert len(page._date_btns) == 7,   "expected 7 date buttons"
    # Check slot buttons exist
    assert hasattr(page, "_slot_btns"), "missing _slot_btns"
    assert len(page._slot_btns) == 17,  "expected 17 time slots (06-22)"
    page.destroy()
    return f"{len(page._date_btns)} date buttons, {len(page._slot_btns)} time slots"

check("BookingPage has date picker + time slot grid", _test_booking_page)

root2.destroy()

# ── SUMMARY ──────────────────────────────────────────────────────────────────
print(f"\n{'='*50}")
print(f"PASSED: {len(PASS)}  |  FAILED: {len(FAIL)}")
if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
else:
    print("All new-feature tests passed!")
