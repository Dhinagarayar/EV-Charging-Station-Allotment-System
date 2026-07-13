"""
station.py - Charging Station Management
EV Charging Station Allotment System

Handles:
- Fetch and search stations
- Filter by type, availability, price
- Sort using DSA merge sort
- Nearest station via Graph (Dijkstra / Haversine)
- Admin CRUD operations
"""
from __future__ import annotations

from models.dsa import (
    SortingAlgorithms, BinarySearch,
    station_cache, station_graph, haversine
)
import database as db

# ---------------------------------------------------------------------------
# Internal cache loader  (lazy – called on first use, not at import time)
# ---------------------------------------------------------------------------
_cache_loaded = False


def _load_station_cache() -> None:
    """Populate hash-table cache and build graph from DB stations."""
    global _cache_loaded
    try:
        stations = db.get_all_stations(active_only=False)
        for s in stations:
            station_cache.insert(s["StationID"], s)
        station_graph.build_from_stations(stations)
        _cache_loaded = True
    except Exception:
        pass  # DB not ready yet – will retry on next call


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------
def get_all_stations(active_only: bool = True) -> list:
    """Return all stations, refreshing cache."""
    _load_station_cache()
    return db.get_all_stations(active_only)


def get_station(station_id: int) -> dict | None:
    """Fast O(1) cache lookup, fallback to DB."""
    cached = station_cache.get(station_id)
    if cached:
        return cached
    station = db.get_station_by_id(station_id)
    if station:
        station_cache.insert(station_id, station)
    return station


def search_stations(query: str) -> list:
    """
    Search stations by name or address (case-insensitive substring).
    Uses linear scan on cached list (small dataset).
    """
    query   = query.strip().lower()
    results = []
    for _, station in station_cache.all_items():
        if (query in station["StationName"].lower() or
                query in station["Address"].lower()):
            results.append(station)
    return results


def filter_stations(stations: list,
                    fast_only: bool = False,
                    slow_only: bool = False,
                    available_only: bool = False,
                    max_price: float | None = None,
                    max_distance: float | None = None,
                    min_rating: float | None = None) -> list:
    """Apply compound filters to a station list."""
    result = []
    for s in stations:
        if fast_only and s.get("FastChargers", 0) == 0:
            continue
        if slow_only and s.get("SlowChargers", 0) == 0:
            continue
        if available_only and s.get("ChargersAvailable", 0) == 0:
            continue
        if max_price is not None and s.get("PricePerkWh", 0) > max_price:
            continue
        if max_distance is not None and s.get("Distance", 0) > max_distance:
            continue
        if min_rating is not None and s.get("Rating", 0) < min_rating:
            continue
        result.append(s)
    return result


def sort_stations(stations: list, criterion: str = "Distance",
                  reverse: bool = False) -> list:
    """
    Sort using DSA merge sort.
    criterion: 'Distance' | 'Price' | 'Availability' | 'Rating'
    """
    return SortingAlgorithms.sort_stations(stations, criterion, reverse)


def get_sorted_filtered_stations(sort_by: str = "Distance",
                                 reverse: bool = False,
                                 **filters) -> list:
    """Convenience: get all active, filter, then sort."""
    stations = get_all_stations(active_only=True)
    filtered = filter_stations(stations, **filters)
    return sort_stations(filtered, sort_by, reverse)


# ---------------------------------------------------------------------------
# Nearest station (Graph + Haversine)
# ---------------------------------------------------------------------------
def find_nearest_stations(user_lat: float, user_lon: float,
                           top_n: int = 5,
                           available_only: bool = True) -> list:
    """
    Return top_n nearest stations sorted by Haversine distance from user.
    Falls back to straight-line distance if graph not populated.
    """
    stations = get_all_stations(active_only=True)
    if available_only:
        stations = [s for s in stations if s.get("ChargersAvailable", 0) > 0]

    # Annotate with real distance from user coordinates
    for s in stations:
        s["_user_distance"] = haversine(
            user_lat, user_lon,
            s.get("Latitude", 0.0), s.get("Longitude", 0.0)
        )

    # DSA: merge sort by computed distance
    sorted_stations = SortingAlgorithms.merge_sort(stations, "_user_distance")
    return sorted_stations[:top_n]


def get_nearest_available_from_station(current_station_id: int) -> dict | None:
    """
    Graph BFS to find nearest available station from a given station node.
    """
    available_ids = {
        s["StationID"]
        for s in get_all_stations(active_only=True)
        if s.get("ChargersAvailable", 0) > 0
    }
    nearest_id = station_graph.bfs_nearest(current_station_id, available_ids)
    return get_station(nearest_id) if nearest_id else None


# ---------------------------------------------------------------------------
# Binary search by StationID
# ---------------------------------------------------------------------------
def search_station_by_id(station_id: int) -> dict | None:
    """
    Binary search on sorted station list.
    Falls back to cache lookup.
    """
    stations = sorted(get_all_stations(active_only=False),
                      key=lambda x: x["StationID"])
    return BinarySearch.search_by_id(stations, station_id, key="StationID")


# ---------------------------------------------------------------------------
# Availability helpers
# ---------------------------------------------------------------------------
def decrement_charger(station_id: int, charger_type: str = "Slow") -> bool:
    """Decrement available charger count when a slot is booked."""
    station = get_station(station_id)
    if not station or station["ChargersAvailable"] <= 0:
        return False

    col = "FastChargers" if charger_type == "Fast" else "SlowChargers"
    if station.get(col, 0) <= 0:
        return False

    db.execute_query(
        f"UPDATE Stations SET ChargersAvailable=ChargersAvailable-1, {col}={col}-1 WHERE StationID=?",
        (station_id,)
    )
    # Refresh cache
    updated = db.get_station_by_id(station_id)
    if updated:
        station_cache.insert(station_id, updated)
    return True


def increment_charger(station_id: int, charger_type: str = "Slow") -> None:
    """Increment available charger count when charging ends / cancellation."""
    col = "FastChargers" if charger_type == "Fast" else "SlowChargers"
    db.execute_query(
        f"""UPDATE Stations
            SET ChargersAvailable = MIN(ChargersAvailable+1, TotalChargers),
                {col} = {col}+1
            WHERE StationID=?""",
        (station_id,)
    )
    updated = db.get_station_by_id(station_id)
    if updated:
        station_cache.insert(station_id, updated)


def update_station_rating(station_id: int, new_rating: float) -> None:
    """Simple rating update (avg would need a rating count column; simplified)."""
    db.execute_query(
        "UPDATE Stations SET Rating=? WHERE StationID=?",
        (round(new_rating, 1), station_id)
    )
    updated = db.get_station_by_id(station_id)
    if updated:
        station_cache.insert(station_id, updated)


# ---------------------------------------------------------------------------
# Admin operations
# ---------------------------------------------------------------------------
def admin_add_station(name: str, address: str, lat: float, lon: float,
                      distance: float, total_chargers: int,
                      fast_chargers: int, slow_chargers: int,
                      price_per_kwh: float, rating: float) -> tuple[bool, str]:
    """Add a new charging station (admin only)."""
    if not name or not address:
        return False, "Station name and address are required."
    if total_chargers <= 0:
        return False, "Total chargers must be positive."
    if fast_chargers + slow_chargers != total_chargers:
        return False, "Fast + Slow chargers must equal Total chargers."
    if price_per_kwh <= 0:
        return False, "Price per kWh must be positive."
    try:
        sid = db.execute_query(
            """INSERT INTO Stations
               (StationName, Address, Latitude, Longitude, Distance,
                TotalChargers, ChargersAvailable, FastChargers, SlowChargers,
                PricePerkWh, Rating)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (name, address, lat, lon, distance,
             total_chargers, total_chargers, fast_chargers, slow_chargers,
             price_per_kwh, rating)
        )
        _load_station_cache()   # rebuild graph
        return True, f"Station '{name}' added with ID {sid}."
    except Exception as e:
        return False, str(e)


def admin_update_station(station_id: int, **kwargs) -> tuple[bool, str]:
    """Update station fields. kwargs = column:value pairs."""
    allowed = {
        "StationName", "Address", "Distance", "TotalChargers",
        "ChargersAvailable", "FastChargers", "SlowChargers",
        "PricePerkWh", "Rating", "IsActive"
    }
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return False, "No valid fields to update."
    cols   = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [station_id]
    db.execute_query(f"UPDATE Stations SET {cols} WHERE StationID=?", tuple(values))
    updated = db.get_station_by_id(station_id)
    if updated:
        station_cache.insert(station_id, updated)
    return True, "Station updated."


def admin_remove_station(station_id: int) -> tuple[bool, str]:
    """Soft-delete: mark station as inactive."""
    station = get_station(station_id)
    if not station:
        return False, "Station not found."
    db.execute_query(
        "UPDATE Stations SET IsActive=0 WHERE StationID=?", (station_id,)
    )
    _load_station_cache()
    return True, f"Station '{station['StationName']}' removed."


# ---------------------------------------------------------------------------
# Analytics helpers
# ---------------------------------------------------------------------------
def get_station_utilisation(station_id: int) -> dict:
    """Return utilisation stats for a single station."""
    station = get_station(station_id)
    if not station:
        return {}
    total    = station.get("TotalChargers", 1)
    avail    = station.get("ChargersAvailable", 0)
    occupied = total - avail
    return {
        "StationID":    station_id,
        "StationName":  station["StationName"],
        "Total":        total,
        "Occupied":     occupied,
        "Available":    avail,
        "Utilisation%": round(occupied / total * 100, 1) if total else 0,
    }


def get_peak_hours() -> list:
    """Return booking counts grouped by hour (for peak-hour detection)."""
    rows = db.fetch_all(
        """SELECT strftime('%H', BookingTime) AS Hour, COUNT(*) AS Count
           FROM Bookings
           WHERE Status != 'Cancelled'
           GROUP BY Hour
           ORDER BY Hour"""
    )
    return rows
