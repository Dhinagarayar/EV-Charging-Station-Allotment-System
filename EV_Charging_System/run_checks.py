"""Deep runtime check - imports every module and reports all errors."""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 1. Init DB first
import database
database.initialise_db()

errors = {}

# Backend modules
for mod in ["auth", "station", "booking", "payment", "analytics", "admin"]:
    try:
        __import__(mod)
        print(f"  [OK] {mod}")
    except Exception as e:
        errors[mod] = traceback.format_exc()
        print(f"  [FAIL] {mod}: {e}")

# UI modules (need Tk root)
import tkinter as tk
root = tk.Tk()
root.withdraw()

for mod in [
    "ui.splash", "ui.login", "ui.register",
    "ui.dashboard", "ui.stations", "ui.booking_ui",
    "ui.charging", "ui.payment_ui", "ui.history",
    "ui.admin_dashboard",
]:
    try:
        __import__(mod)
        print(f"  [OK] {mod}")
    except Exception as e:
        errors[mod] = traceback.format_exc()
        print(f"  [FAIL] {mod}: {e}")

root.destroy()

if errors:
    print("\n=== FULL TRACEBACKS ===")
    for mod, tb in errors.items():
        print(f"\n--- {mod} ---\n{tb}")
else:
    print("\nAll modules import cleanly!")
