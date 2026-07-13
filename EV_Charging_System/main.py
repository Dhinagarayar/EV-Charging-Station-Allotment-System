"""
main.py - Application Entry Point
EV Charging Station Allotment System

Manages:
  - App window and theme
  - Screen routing (navigate_to)
  - Splash screen → Login → Dashboard flow
  - Admin vs User routing
"""

import customtkinter as ctk
import sys, os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database
from utils.theme import CLR

# ---------------------------------------------------------------------------
# CustomTkinter global theme
# ---------------------------------------------------------------------------
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")


class EVChargingApp(ctk.CTk):
    """Root application window with full page-routing system."""

    WIN_W = 1280
    WIN_H = 780

    def __init__(self):
        super().__init__()
        self.title("EV Charging Station Allotment System")
        self.geometry(f"{self.WIN_W}x{self.WIN_H}")
        self.minsize(1100, 680)
        self.configure(fg_color=CLR["bg"])
        self._center_window()

        # Initialise DB first
        database.initialise_db()

        # Container frame that holds all pages
        self._container = ctk.CTkFrame(self, fg_color=CLR["bg"], corner_radius=0)
        self._container.pack(fill="both", expand=True)
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self._current_frame = None
        self._show_splash()

    # ------------------------------------------------------------------
    def _center_window(self) -> None:
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - self.WIN_W) // 2
        y  = (sh - self.WIN_H) // 2
        self.geometry(f"{self.WIN_W}x{self.WIN_H}+{x}+{y}")

    # ------------------------------------------------------------------
    def _show_splash(self) -> None:
        """Show splash screen; schedule it after mainloop starts."""
        self.withdraw()          # hide main window during splash
        self.after(100, self._launch_splash)

    def _launch_splash(self) -> None:
        from ui.splash import SplashScreen
        def on_done():
            self.deiconify()     # show main window once splash finishes
            self.navigate_to("login")
        SplashScreen(self, on_complete=on_done)

    # ------------------------------------------------------------------
    def navigate_to(self, page: str, **kwargs) -> None:
        """
        Route to a page by name.
        kwargs passed to page constructors (e.g. station_id, booking_id).
        """
        # Destroy current content
        if self._current_frame:
            try:
                self._current_frame.destroy()
            except Exception:
                pass
            self._current_frame = None

        frame = self._build_page(page, **kwargs)
        if frame:
            frame.grid(row=0, column=0, sticky="nsew")
            self._current_frame = frame

    # ------------------------------------------------------------------
    def _build_page(self, page: str, **kwargs):
        """Construct and return the page frame for the given page key."""
        nav = self.navigate_to  # shorthand

        # ---------- Auth pages ----------
        if page == "login":
            from ui.login import LoginPage
            return LoginPage(self._container, nav)

        if page == "register":
            from ui.register import RegisterPage
            return RegisterPage(self._container, nav)

        if page == "forgot":
            from ui.login import ForgotPasswordPage
            return ForgotPasswordPage(self._container, nav)

        # ---------- User dashboard shell ----------
        if page in ("dashboard", "home", "stations", "book_slot",
                    "bookings", "history", "payments", "profile",
                    "charging", "payment", "station_detail"):
            return self._build_user_shell(page, **kwargs)

        # ---------- Admin dashboard shell ----------
        if page in ("admin_dashboard", "overview",
                    "a_stations", "a_users", "a_bookings",
                    "a_revenue", "a_analytics", "a_monitor"):
            return self._build_admin_shell(page, **kwargs)

        return None

    # ------------------------------------------------------------------
    def _build_user_shell(self, page: str, **kwargs):
        """User shell: sidebar on left + content area on right."""
        from ui.dashboard import Sidebar

        # Map page aliases
        sidebar_key = {
            "dashboard": "home", "home": "home",
            "stations": "stations", "book_slot": "stations",
            "bookings": "bookings", "history": "history",
            "payments": "payments", "profile": "profile",
            "charging": "bookings", "payment": "payments",
            "station_detail": "stations",
        }.get(page, "home")

        shell = ctk.CTkFrame(self._container, fg_color=CLR["bg"], corner_radius=0)
        shell.grid_rowconfigure(0, weight=1)
        shell.grid_columnconfigure(1, weight=1)

        sidebar = Sidebar(shell, self.navigate_to, active_page=sidebar_key)
        sidebar.grid(row=0, column=0, sticky="ns")

        content = self._build_user_content(shell, page, **kwargs)
        if content:
            content.grid(row=0, column=1, sticky="nsew")

        return shell

    def _build_user_content(self, shell, page: str, **kwargs):
        nav = self.navigate_to

        if page in ("dashboard", "home"):
            from ui.dashboard import HomePanel
            return HomePanel(shell, nav)

        if page == "stations":
            from ui.stations import StationsPage
            return StationsPage(shell, nav)

        if page == "book_slot":
            from ui.booking_ui import BookingPage
            return BookingPage(shell, nav,
                               station_id=kwargs.get("station_id"))

        if page == "bookings":
            from ui.dashboard import BookingsPanel
            return BookingsPanel(shell, nav)

        if page == "history":
            from ui.history import HistoryPage
            return HistoryPage(shell, nav)

        if page in ("payments", "payment"):
            from ui.payment_ui import PaymentPage
            return PaymentPage(shell, nav,
                               booking_id=kwargs.get("booking_id"))

        if page == "profile":
            from ui.dashboard import ProfilePanel
            return ProfilePanel(shell, nav)

        if page == "charging":
            from ui.charging import ChargingScreen
            return ChargingScreen(shell, nav,
                                  booking_id=kwargs.get("booking_id"))

        if page == "station_detail":
            from ui.station_detail import StationDetailPage
            return StationDetailPage(shell, nav,
                                     station_id=kwargs.get("station_id"))

        return None

    # ------------------------------------------------------------------
    def _build_admin_shell(self, page: str, **kwargs):
        """Admin shell: admin sidebar + content area."""
        from ui.admin_dashboard import AdminSidebar

        admin_key = {
            "admin_dashboard": "overview", "overview": "overview",
            "a_stations": "a_stations", "a_users": "a_users",
            "a_bookings": "a_bookings", "a_revenue": "a_revenue",
            "a_analytics": "a_analytics", "a_monitor": "a_monitor",
        }.get(page, "overview")

        shell = ctk.CTkFrame(self._container, fg_color=CLR["bg"], corner_radius=0)
        shell.grid_rowconfigure(0, weight=1)
        shell.grid_columnconfigure(1, weight=1)

        sidebar = AdminSidebar(shell, self.navigate_to, active=admin_key)
        sidebar.grid(row=0, column=0, sticky="ns")

        content = self._build_admin_content(shell, page)
        if content:
            content.grid(row=0, column=1, sticky="nsew")

        return shell

    def _build_admin_content(self, shell, page: str):
        from ui.admin_dashboard import (
            AdminOverviewPanel, AdminStationsPanel,
            AdminUsersPanel, AdminBookingsPanel, AdminRevenuePanel,
        )

        mapping = {
            "admin_dashboard": AdminOverviewPanel,
            "overview":        AdminOverviewPanel,
            "a_stations":      AdminStationsPanel,
            "a_users":         AdminUsersPanel,
            "a_bookings":      AdminBookingsPanel,
            "a_revenue":       AdminRevenuePanel,
            "a_analytics":     AdminOverviewPanel,
            "a_monitor":       AdminBookingsPanel,
        }
        cls = mapping.get(page)
        return cls(shell) if cls else None


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app = EVChargingApp()
    app.mainloop()
