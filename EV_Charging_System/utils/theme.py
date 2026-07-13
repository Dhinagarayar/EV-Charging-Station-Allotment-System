"""
utils/theme.py - Shared UI constants, colours, fonts, and helper widgets
"""

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
CLR = {
    # Primary brand
    "primary":      "#16A34A",   # green
    "primary_dark": "#15803D",
    "primary_light":"#DCFCE7",
    # Secondary
    "secondary":    "#2563EB",   # blue
    "secondary_dk": "#1D4ED8",
    "secondary_lt": "#DBEAFE",
    # Accent
    "accent":       "#F59E0B",   # orange
    "accent_dark":  "#D97706",
    # Status
    "success":      "#22C55E",
    "warning":      "#F59E0B",
    "error":        "#EF4444",
    "info":         "#3B82F6",
    # Neutrals
    "bg":           "#F9FAFB",
    "bg_card":      "#FFFFFF",
    "bg_dark":      "#111827",
    "sidebar":      "#0F172A",
    "sidebar_hover":"#1E293B",
    "text":         "#111827",
    "text_muted":   "#6B7280",
    "text_white":   "#FFFFFF",
    "border":       "#E5E7EB",
    "border_focus": "#16A34A",
    # Charging status
    "charging":     "#16A34A",
    "waiting":      "#F59E0B",
    "completed":    "#2563EB",
    "cancelled":    "#EF4444",
    "pending":      "#8B5CF6",
}

# ---------------------------------------------------------------------------
# Font sizes
# ---------------------------------------------------------------------------
FONT = {
    "h1":    ("Segoe UI", 28, "bold"),
    "h2":    ("Segoe UI", 22, "bold"),
    "h3":    ("Segoe UI", 18, "bold"),
    "h4":    ("Segoe UI", 14, "bold"),
    "body":  ("Segoe UI", 12),
    "small": ("Segoe UI", 10),
    "tiny":  ("Segoe UI", 9),
    "mono":  ("Consolas", 11),
    "icon":  ("Segoe UI Emoji", 18),
}

# ---------------------------------------------------------------------------
# Status colour mapping
# ---------------------------------------------------------------------------
def status_color(status: str) -> str:
    mapping = {
        "Active":    CLR["charging"],
        "Waiting":   CLR["waiting"],
        "Completed": CLR["completed"],
        "Cancelled": CLR["cancelled"],
        "Pending":   CLR["pending"],
        "Paid":      CLR["success"],
        "Failed":    CLR["error"],
        "Refunded":  CLR["info"],
    }
    return mapping.get(status, CLR["text_muted"])


def payment_color(status: str) -> str:
    return status_color(status)


# ---------------------------------------------------------------------------
# Tint helper – returns a light background colour for icon badges
# ---------------------------------------------------------------------------
_TINT_MAP = {
    CLR["primary"]:   "#D1FAE5",
    CLR["secondary"]: "#DBEAFE",
    CLR["accent"]:    "#FEF3C7",
    CLR["error"]:     "#FEE2E2",
    CLR["success"]:   "#DCFCE7",
    CLR["info"]:      "#DBEAFE",
    CLR["warning"]:   "#FEF3C7",
    CLR["purple"]:    "#EDE9FE",
} if False else {}   # populated below

def _build_tint_map():
    return {
        "#16A34A": "#D1FAE5",
        "#2563EB": "#DBEAFE",
        "#F59E0B": "#FEF3C7",
        "#EF4444": "#FEE2E2",
        "#22C55E": "#DCFCE7",
        "#3B82F6": "#DBEAFE",
        "#8B5CF6": "#EDE9FE",
        "#06B6D4": "#CFFAFE",
        "#EC4899": "#FCE7F3",
        "#84CC16": "#ECFCCB",
    }

_TINT = _build_tint_map()


def tint(color: str) -> str:
    """Return a light tint of a brand colour safe for CTk fg_color."""
    return _TINT.get(color, CLR["bg"])
