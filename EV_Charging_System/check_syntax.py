"""
check_syntax.py - Syntax checker for all Python files in the project.
"""
import ast
import os
import sys

TARGET_FILES = [
    "database.py",
    "booking.py",
    "main.py",
    "ui/booking_ui.py",
    "ui/stations.py",
    "ui/station_detail.py",
    "utils/theme.py",
    "auth.py",
    "station.py",
    "payment.py",
    "analytics.py",
    "admin.py",
    "models/dsa.py",
]

BASE = os.path.dirname(os.path.abspath(__file__))
errors = []
checked = 0

for rel in TARGET_FILES:
    path = os.path.join(BASE, rel)
    if not os.path.exists(path):
        print(f"  [SKIP]  {rel}  (not found)")
        continue
    try:
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        ast.parse(src, filename=rel)
        print(f"  [OK]    {rel}")
        checked += 1
    except SyntaxError as e:
        print(f"  [ERROR] {rel}  line {e.lineno}: {e.msg}")
        errors.append((rel, e))

print()
print(f"Checked {checked + len(errors)} file(s). "
      f"{len(errors)} error(s) found.")
if errors:
    sys.exit(1)
else:
    print("All files pass syntax check.")
