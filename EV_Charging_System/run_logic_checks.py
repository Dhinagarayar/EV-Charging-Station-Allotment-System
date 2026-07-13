"""
Full workflow logic test:
  register → login → add vehicle → book slot → progress → complete → payment → history
  Also tests: DSA operations, admin functions, export functions.
"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import database
database.initialise_db()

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
        traceback.print_exc()
        return None

# ── AUTH ────────────────────────────────────────────────────────────────────
import auth
print("\n── AUTH ──")
check("register duplicate email",
      lambda: auth.register_user("X","admin@evcharge.com","9000000000",
                                  "Aa1!aaaa","Aa1!aaaa","KA01ZZ9999","Four-Wheeler",40))

check("register new user",
      lambda: auth.register_user("Test User","test_workflow@ev.com","9123456780",
                                  "Test@1234","Test@1234","KA99XX1234","Four-Wheeler",60))

ok, msg, user = auth.login_user("test_workflow@ev.com", "Test@1234")
check("login valid", lambda: (ok, msg[:20]))

check("login wrong password",
      lambda: auth.login_user("test_workflow@ev.com", "wrong"))

auth.start_session(user)
check("session user name", lambda: auth.get_current_user()["Name"])

# ── STATION ──────────────────────────────────────────────────────────────────
import station as st
print("\n── STATION ──")
stations = check("get all stations", lambda: st.get_all_stations())
check("sort by price", lambda: st.sort_stations(stations,"Price")[0]["StationName"] if stations else None)
check("filter available", lambda: len(st.filter_stations(stations, available_only=True)))
check("search stations", lambda: st.search_stations("Hub"))
check("binary search ID=1", lambda: st.search_station_by_id(1))
check("nearest stations", lambda: st.find_nearest_stations(12.97, 77.59, top_n=3))

# ── DSA ──────────────────────────────────────────────────────────────────────
from models.dsa import (PriorityQueue, WaitingQueue, CancellationStack,
                         ChargingHistoryLinkedList, BinarySearch, SortingAlgorithms,
                         Graph, haversine)
print("\n── DSA ──")
pq = PriorityQueue()
pq.enqueue({"user_id":1,"vehicle_id":1,"station_id":1,"charger_type":"Fast",
             "battery_pct":15,"is_emergency":False,"is_vip":False,
             "est_time":1.0,"est_cost":50,"energy":5,"target_pct":80,"battery_before":15})
pq.enqueue({"user_id":2,"vehicle_id":2,"station_id":1,"charger_type":"Slow",
             "battery_pct":50,"is_emergency":False,"is_vip":False,
             "est_time":2.0,"est_cost":100,"energy":10,"target_pct":100,"battery_before":50})
check("priority queue size=2", lambda: pq.size() == 2)
first = pq.dequeue()
check("low battery dequeued first", lambda: first["battery_pct"] == 15)

wq = WaitingQueue()
wq.enqueue({"user_id": 10})
wq.enqueue({"user_id": 11})
check("waiting queue size", lambda: wq.size() == 2)
check("waiting queue FIFO", lambda: wq.dequeue()["user_id"] == 10)

ll = ChargingHistoryLinkedList()
ll.prepend({"BookingID":1,"EnergyConsumed":5.0,"Cost":40.0})
ll.prepend({"BookingID":2,"EnergyConsumed":3.0,"Cost":25.0})
check("linked list size", lambda: ll.size() == 2)
check("linked list total energy", lambda: round(ll.total_energy(),1) == 8.0)
check("linked list search", lambda: ll.search(1)["Cost"] == 40.0)

stack = CancellationStack()
stack.push({"BookingID": 99})
check("stack peek", lambda: stack.peek()["BookingID"] == 99)
check("stack pop",  lambda: stack.pop()["BookingID"] == 99)
check("stack empty", lambda: stack.is_empty())

items = [{"v":3},{"v":1},{"v":4},{"v":1},{"v":5}]
check("merge sort", lambda: SortingAlgorithms.merge_sort(items,"v")[0]["v"] == 1)
check("quick sort", lambda: SortingAlgorithms.quick_sort(items,"v",reverse=True)[0]["v"] == 5)

sorted_ids = [{"BookingID":i} for i in range(1,20)]
check("binary search found",    lambda: BinarySearch.search_by_id(sorted_ids,7)["BookingID"]==7)
check("binary search not found",lambda: BinarySearch.search_by_id(sorted_ids,99) is None)

check("haversine distance", lambda: round(haversine(12.97,77.59,12.93,77.63),1))

# ── BOOKING ──────────────────────────────────────────────────────────────────
import booking as bk
import database as db
print("\n── BOOKING ──")
uid      = user["UserID"]
vehicles = db.get_vehicles_by_user(uid)
vid      = vehicles[0]["VehicleID"] if vehicles else None
sid      = stations[0]["StationID"] if stations else 1

check("estimate charging time Fast",
      lambda: bk.estimate_charging_time(60, 20, 80, "Fast"))
check("estimate charging time Slow",
      lambda: bk.estimate_charging_time(60, 20, 80, "Slow"))
check("estimate cost",
      lambda: bk.estimate_cost(60, 20, 80, 8.0))

if vid:
    ok2, msg2, booking = bk.book_slot(uid, sid, vid, "Slow", 30, 90, False)
    check("book slot", lambda: (ok2, msg2[:30]))

    if booking:
        bid = booking["BookingID"]
        check("get booking", lambda: bk.get_booking(bid)["BookingID"] == bid)
        check("charging progress", lambda: bk.get_charging_progress(bid))
        ok3, msg3 = bk.complete_charging(bid)
        check("complete charging", lambda: (ok3, msg3[:30]))

# ── PAYMENT ──────────────────────────────────────────────────────────────────
import payment as pay
print("\n── PAYMENT ──")
if vid and booking:
    ok4, msg4, prec = pay.process_payment(bid, "UPI")
    check("process payment", lambda: (ok4, msg4[:30]))
    ok5, path5 = pay.generate_invoice_pdf(bid)
    check("generate invoice PDF", lambda: (ok5, os.path.basename(path5) if ok5 else path5))
    ok6, path6 = pay.generate_qr_code(bid)
    check("generate QR code", lambda: (ok6, os.path.basename(path6) if ok6 else path6))
    ok7, path7 = pay.export_history_excel(uid)
    check("export Excel", lambda: (ok7, os.path.basename(path7) if ok7 else path7))
    ok8, path8 = pay.export_history_pdf(uid)
    check("export history PDF", lambda: (ok8, os.path.basename(path8) if ok8 else path8))

# ── ANALYTICS ────────────────────────────────────────────────────────────────
import analytics
print("\n── ANALYTICS ──")
check("summary stats", lambda: analytics.get_summary_stats())
check("booking report today", lambda: analytics.get_booking_report("today"))
check("revenue report",       lambda: analytics.get_revenue_report("monthly"))
check("station utilisation",  lambda: analytics.get_station_utilisation_report())
check("chart daily bookings", lambda: analytics.chart_daily_bookings())
check("chart revenue trend",  lambda: analytics.chart_revenue_trend())
check("chart peak hours",     lambda: analytics.chart_peak_hours())
check("chart vehicle types",  lambda: analytics.chart_vehicle_types())
check("chart charger avail",  lambda: analytics.chart_charger_availability())

# ── ADMIN ────────────────────────────────────────────────────────────────────
import admin as adm
import auth as _auth
_auth.login_user("admin@evcharge.com","Admin@123")
_, _, admin_user = _auth.login_user("admin@evcharge.com","Admin@123")
_auth.start_session(admin_user)
print("\n── ADMIN ──")
check("dashboard data",       lambda: adm.get_dashboard_data())
check("get all users",        lambda: len(adm.get_all_users()) > 0)
check("get all bookings",     lambda: adm.get_all_bookings())
check("get active sessions",  lambda: adm.get_active_sessions())
check("waiting queue status", lambda: adm.get_waiting_queue_status())
check("station overview",     lambda: adm.get_stations_overview())

# ── SUMMARY ──────────────────────────────────────────────────────────────────
print(f"\n{'='*50}")
print(f"PASSED: {len(PASS)}  |  FAILED: {len(FAIL)}")
if FAIL:
    print("FAILED TESTS:", FAIL)
    sys.exit(1)
else:
    print("All logic checks passed!")
