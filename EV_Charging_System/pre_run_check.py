"""Quick pre-launch check: DB init, column migration, backend imports."""
import sys, os, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Initialising database...")
import database
database.initialise_db()

# Verify columns exist
conn = sqlite3.connect(os.path.join("database", "ev_charging.db"))
cols = [r[1] for r in conn.execute("PRAGMA table_info(Bookings)").fetchall()]
conn.close()
print("Bookings columns:", cols)
assert "SlotDate" in cols, "MISSING: SlotDate"
assert "SlotTime" in cols, "MISSING: SlotTime"
print("✓ SlotDate and SlotTime present")

# Import all backend modules
import booking, station, auth, payment, analytics, admin
print("✓ All backend imports OK")

# Verify new helpers exist
assert hasattr(database, "get_booked_slots"),      "MISSING: database.get_booked_slots"
assert hasattr(booking, "get_booked_time_slots"),  "MISSING: booking.get_booked_time_slots"
assert hasattr(booking, "book_slot"),              "MISSING: booking.book_slot"
print("✓ All new helper functions exist")

# Quick smoke test of get_booked_slots
result = database.get_booked_slots(1, "2026-07-13", "Slow")
print(f"✓ get_booked_slots returned: {result}")

print("\nAll pre-launch checks passed. Starting app...")
