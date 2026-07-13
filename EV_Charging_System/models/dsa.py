"""
models/dsa.py - Data Structures & Algorithms
EV Charging Station Allotment System

Implements:
  - PriorityQueue   (heapq)        - emergency / low-battery priority
  - WaitingQueue    (collections.deque) - FIFO waiting list
  - HashTable       (dict wrapper) - fast O(1) lookup
  - Graph           (adjacency list) - nearest station BFS/Dijkstra
  - BinarySearch    - search booking/vehicle IDs in sorted list
  - SortingAlgorithms - merge sort for stations
  - LinkedList      - charging history chain
  - Stack           - undo cancellation
"""
from __future__ import annotations

import heapq
from collections import deque, defaultdict
import math


# =============================================================================
# 1. PRIORITY QUEUE – heapq-based with custom priority rules
# =============================================================================
class PriorityQueue:
    """
    Min-heap priority queue.
    Priority levels (lower = higher priority):
        0 – Emergency vehicle
        1 – Battery < 20 %
        2 – VIP user
        3 – Normal user
    """

    def __init__(self):
        self._heap: list = []
        self._counter: int = 0   # tie-breaker to ensure FIFO within same priority

    @staticmethod
    def calculate_priority(battery_pct: float, is_emergency: bool = False,
                           is_vip: bool = False) -> int:
        if is_emergency:
            return 0
        if battery_pct < 20:
            return 1
        if is_vip:
            return 2
        return 3

    def enqueue(self, vehicle_data: dict) -> None:
        """
        vehicle_data must contain:
            user_id, vehicle_id, battery_pct, is_emergency, is_vip, station_id
        """
        priority = self.calculate_priority(
            vehicle_data.get("battery_pct", 100),
            vehicle_data.get("is_emergency", False),
            vehicle_data.get("is_vip", False),
        )
        entry = (priority, self._counter, vehicle_data)
        heapq.heappush(self._heap, entry)
        self._counter += 1

    def dequeue(self) -> dict | None:
        """Pop highest-priority vehicle."""
        if self._heap:
            _, _, data = heapq.heappop(self._heap)
            return data
        return None

    def peek(self) -> dict | None:
        """View top without removing."""
        if self._heap:
            return self._heap[0][2]
        return None

    def size(self) -> int:
        return len(self._heap)

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def to_list(self) -> list:
        """Return all items sorted by priority (non-destructive)."""
        return [item[2] for item in sorted(self._heap)]


# =============================================================================
# 2. WAITING QUEUE – FIFO deque
# =============================================================================
class WaitingQueue:
    """Standard FIFO queue for vehicles waiting for a charger slot."""

    def __init__(self):
        self._queue: deque = deque()

    def enqueue(self, item: dict) -> None:
        self._queue.append(item)

    def dequeue(self) -> dict | None:
        return self._queue.popleft() if self._queue else None

    def peek(self) -> dict | None:
        return self._queue[0] if self._queue else None

    def size(self) -> int:
        return len(self._queue)

    def is_empty(self) -> bool:
        return len(self._queue) == 0

    def to_list(self) -> list:
        return list(self._queue)

    def remove_by_user(self, user_id: int) -> bool:
        """Cancel waiting – remove a specific user from the queue."""
        for item in self._queue:
            if item.get("user_id") == user_id:
                self._queue.remove(item)
                return True
        return False


# =============================================================================
# 3. HASH TABLE – dictionary wrapper for O(1) lookup
# =============================================================================
class HashTable:
    """Thin wrapper around Python dict to make DSA usage explicit."""

    def __init__(self):
        self._table: dict = {}

    def insert(self, key, value) -> None:
        self._table[key] = value

    def get(self, key):
        return self._table.get(key)

    def delete(self, key) -> bool:
        if key in self._table:
            del self._table[key]
            return True
        return False

    def exists(self, key) -> bool:
        return key in self._table

    def all_items(self) -> list:
        return list(self._table.items())

    def size(self) -> int:
        return len(self._table)

    def __repr__(self):
        return f"HashTable({self._table})"


# Station cache – populated at runtime
station_cache    = HashTable()   # StationID -> station dict
user_cache       = HashTable()   # UserID    -> user dict
booking_cache    = HashTable()   # BookingID -> booking dict


# =============================================================================
# 4. GRAPH – Charging station network for nearest-station search
# =============================================================================
class Graph:
    """
    Weighted undirected graph representing stations and road distances.
    Nodes: station IDs (int)
    Edges: (station_a, station_b, distance_km)
    """

    def __init__(self):
        self._adj: dict = defaultdict(list)  # node -> [(neighbour, weight)]

    def add_station(self, station_id: int) -> None:
        if station_id not in self._adj:
            self._adj[station_id] = []

    def add_edge(self, a: int, b: int, distance: float) -> None:
        self._adj[a].append((b, distance))
        self._adj[b].append((a, distance))

    def dijkstra(self, start: int) -> dict:
        """Return shortest distances from start to all reachable nodes."""
        dist = {node: float("inf") for node in self._adj}
        dist[start] = 0
        pq = [(0, start)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in self._adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return dist

    def bfs_nearest(self, start: int, available_only: set) -> int | None:
        """BFS to find nearest available station."""
        visited = set()
        queue   = deque([start])
        visited.add(start)
        while queue:
            node = queue.popleft()
            if node in available_only and node != start:
                return node
            for neighbour, _ in self._adj.get(node, []):
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)
        return None

    def build_from_stations(self, stations: list) -> None:
        """
        Auto-build graph edges using Haversine distance between stations.
        Connects each station to its 3 nearest neighbours.
        stations: list of dicts with StationID, Latitude, Longitude
        """
        for s in stations:
            self.add_station(s["StationID"])

        for i, s1 in enumerate(stations):
            distances = []
            for j, s2 in enumerate(stations):
                if i == j:
                    continue
                d = haversine(s1["Latitude"], s1["Longitude"],
                              s2["Latitude"], s2["Longitude"])
                distances.append((d, s2["StationID"]))
            distances.sort()
            for d, sid in distances[:3]:    # connect to 3 nearest
                self.add_edge(s1["StationID"], sid, d)


# =============================================================================
# 5. BINARY SEARCH
# =============================================================================
class BinarySearch:
    """Binary search on sorted lists of dicts."""

    @staticmethod
    def search_by_id(sorted_list: list, target_id: int, key: str = "BookingID") -> dict | None:
        """
        Iterative binary search.
        sorted_list must be sorted ascending by `key`.
        """
        lo, hi = 0, len(sorted_list) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            mid_val = sorted_list[mid][key]
            if mid_val == target_id:
                return sorted_list[mid]
            elif mid_val < target_id:
                lo = mid + 1
            else:
                hi = mid - 1
        return None

    @staticmethod
    def search_by_field(sorted_list: list, target, key: str) -> int:
        """Return index of target or -1."""
        lo, hi = 0, len(sorted_list) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if sorted_list[mid][key] == target:
                return mid
            elif sorted_list[mid][key] < target:
                lo = mid + 1
            else:
                hi = mid - 1
        return -1


# =============================================================================
# 6. SORTING ALGORITHMS – Merge Sort and Quick Sort for station lists
# =============================================================================
class SortingAlgorithms:

    @staticmethod
    def merge_sort(arr: list, key: str, reverse: bool = False) -> list:
        """Stable O(n log n) merge sort."""
        if len(arr) <= 1:
            return arr
        mid   = len(arr) // 2
        left  = SortingAlgorithms.merge_sort(arr[:mid],  key, reverse)
        right = SortingAlgorithms.merge_sort(arr[mid:],  key, reverse)
        return SortingAlgorithms._merge(left, right, key, reverse)

    @staticmethod
    def _merge(left: list, right: list, key: str, reverse: bool) -> list:
        result, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            lv = left[i][key]
            rv = right[j][key]
            condition = lv > rv if reverse else lv <= rv
            if condition:
                result.append(left[i]); i += 1
            else:
                result.append(right[j]); j += 1
        result.extend(left[i:])
        result.extend(right[j:])
        return result

    @staticmethod
    def quick_sort(arr: list, key: str, reverse: bool = False) -> list:
        """In-place O(n log n) avg quick sort on a copy."""
        arr = arr[:]
        SortingAlgorithms._quick_sort_helper(arr, 0, len(arr) - 1, key, reverse)
        return arr

    @staticmethod
    def _quick_sort_helper(arr, lo, hi, key, reverse):
        if lo < hi:
            p = SortingAlgorithms._partition(arr, lo, hi, key, reverse)
            SortingAlgorithms._quick_sort_helper(arr, lo, p - 1, key, reverse)
            SortingAlgorithms._quick_sort_helper(arr, p + 1, hi, key, reverse)

    @staticmethod
    def _partition(arr, lo, hi, key, reverse):
        pivot = arr[hi][key]
        i     = lo - 1
        for j in range(lo, hi):
            condition = arr[j][key] > pivot if reverse else arr[j][key] <= pivot
            if condition:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[hi] = arr[hi], arr[i + 1]
        return i + 1

    @staticmethod
    def sort_stations(stations: list, criterion: str = "Distance",
                      reverse: bool = False) -> list:
        """
        Sort stations by criterion.
        criterion: 'Distance' | 'PricePerkWh' | 'ChargersAvailable' | 'Rating'
        """
        key_map = {
            "Distance":          "Distance",
            "Price":             "PricePerkWh",
            "Availability":      "ChargersAvailable",
            "Rating":            "Rating",
        }
        key = key_map.get(criterion, "Distance")
        rev = reverse if criterion not in ("Distance", "Price") else reverse
        return SortingAlgorithms.merge_sort(stations, key, rev)


# =============================================================================
# 7. LINKED LIST – Charging history chain
# =============================================================================
class HistoryNode:
    def __init__(self, data: dict):
        self.data: dict = data
        self.next: "HistoryNode | None" = None


class ChargingHistoryLinkedList:
    """Singly linked list storing charging session history."""

    def __init__(self):
        self.head: HistoryNode | None = None
        self._size: int = 0

    def prepend(self, data: dict) -> None:
        """O(1) insert at head (newest first)."""
        node       = HistoryNode(data)
        node.next  = self.head
        self.head  = node
        self._size += 1

    def append(self, data: dict) -> None:
        """O(n) insert at tail (oldest first)."""
        node = HistoryNode(data)
        if not self.head:
            self.head = node
        else:
            cur = self.head
            while cur.next:
                cur = cur.next
            cur.next = node
        self._size += 1

    def to_list(self) -> list:
        result, cur = [], self.head
        while cur:
            result.append(cur.data)
            cur = cur.next
        return result

    def size(self) -> int:
        return self._size

    def search(self, booking_id: int) -> dict | None:
        cur = self.head
        while cur:
            if cur.data.get("BookingID") == booking_id:
                return cur.data
            cur = cur.next
        return None

    def total_energy(self) -> float:
        total, cur = 0.0, self.head
        while cur:
            total += cur.data.get("EnergyConsumed", 0.0)
            cur = cur.next
        return total

    def total_cost(self) -> float:
        total, cur = 0.0, self.head
        while cur:
            total += cur.data.get("Cost", 0.0)
            cur = cur.next
        return total


# =============================================================================
# 8. STACK – Undo booking cancellation
# =============================================================================
class CancellationStack:
    """
    LIFO stack storing cancelled bookings so they can be restored (undo).
    Max depth: 20
    """

    MAX_SIZE = 20

    def __init__(self):
        self._stack: list = []

    def push(self, booking: dict) -> None:
        if len(self._stack) >= self.MAX_SIZE:
            self._stack.pop(0)   # drop oldest to prevent memory bloat
        self._stack.append(booking)

    def pop(self) -> dict | None:
        return self._stack.pop() if self._stack else None

    def peek(self) -> dict | None:
        return self._stack[-1] if self._stack else None

    def is_empty(self) -> bool:
        return len(self._stack) == 0

    def size(self) -> int:
        return len(self._stack)

    def clear(self) -> None:
        self._stack.clear()


# =============================================================================
# Utility – Haversine distance (km) between two lat/lon points
# =============================================================================
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0   # Earth radius km
    phi1, phi2   = math.radians(lat1), math.radians(lat2)
    dphi         = math.radians(lat2 - lat1)
    dlambda      = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# =============================================================================
# Global DSA instances (singleton pattern)
# =============================================================================
priority_queue       = PriorityQueue()
waiting_queue        = WaitingQueue()
cancellation_stack   = CancellationStack()
station_graph        = Graph()
history_list         = ChargingHistoryLinkedList()
