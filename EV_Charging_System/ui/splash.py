"""
ui/splash.py - Splash Screen
EV Charging Station Allotment System

Animated splash screen with:
  - EV logo (drawn with canvas)
  - Animated lightning bolt
  - Loading progress bar
  - Smooth fade-in effect
  - Auto-transition to login
"""

import customtkinter as ctk
import tkinter as tk
import threading
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT


class SplashScreen(ctk.CTkToplevel):
    """Animated splash screen shown at startup."""

    DURATION = 3.5       # total display seconds
    BAR_STEPS = 100      # loading bar increments

    def __init__(self, parent, on_complete=None):
        super().__init__(parent)
        self.on_complete  = on_complete
        self._progress    = 0
        self._cancelled   = False

        # Window setup
        self.title("EV Charging Station")
        self.resizable(False, False)
        self.overrideredirect(True)   # borderless
        self._center(600, 400)
        self.configure(fg_color=CLR["bg_dark"])
        self.lift()
        self.focus_force()

        self._build_ui()
        self._start_animation()

    def _center(self, w: int, h: int) -> None:
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        # Main container
        self.main = ctk.CTkFrame(self, fg_color=CLR["bg_dark"], corner_radius=0)
        self.main.pack(fill="both", expand=True)

        # Top decorative bar
        ctk.CTkFrame(self.main, height=4, fg_color=CLR["primary"],
                     corner_radius=0).pack(fill="x")

        # Canvas for EV logo animation (plain tk.Canvas for drawing support)
        self.canvas = tk.Canvas(
            self.main, width=600, height=180,
            bg=CLR["bg_dark"], highlightthickness=0
        )
        self.canvas.pack(pady=(30, 0))
        self._draw_logo()

        # Title
        ctk.CTkLabel(
            self.main,
            text="EV Charging Station",
            font=("Segoe UI", 32, "bold"),
            text_color=CLR["text_white"],
        ).pack()

        ctk.CTkLabel(
            self.main,
            text="Smart • Sustainable • Efficient",
            font=FONT["body"],
            text_color=CLR["primary"],
        ).pack(pady=(2, 0))

        # Loading section
        load_frame = ctk.CTkFrame(self.main, fg_color="transparent")
        load_frame.pack(fill="x", padx=60, pady=20)

        self.status_label = ctk.CTkLabel(
            load_frame,
            text="Initialising system...",
            font=FONT["small"],
            text_color=CLR["text_muted"],
        )
        self.status_label.pack(anchor="w", pady=(0, 4))

        self.progress_bar = ctk.CTkProgressBar(
            load_frame,
            height=8,
            corner_radius=4,
            progress_color=CLR["primary"],
            fg_color="#1F2937",
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x")

        self.pct_label = ctk.CTkLabel(
            load_frame,
            text="0%",
            font=FONT["tiny"],
            text_color=CLR["text_muted"],
        )
        self.pct_label.pack(anchor="e", pady=(2, 0))

        # Bottom bar
        ctk.CTkFrame(self.main, height=4, fg_color=CLR["secondary"],
                     corner_radius=0).pack(fill="x", side="bottom")

        # Version label
        ctk.CTkLabel(
            self.main,
            text="v1.0.0  |  Final Year Project",
            font=FONT["tiny"],
            text_color="#4B5563",
        ).pack(side="bottom", pady=4)

    def _draw_logo(self) -> None:
        """Draw a stylised EV car + charging bolt on canvas."""
        c = self.canvas

        # Glow circle
        for r in range(60, 30, -5):
            alpha_hex = format(int(255 * (60 - r) / 30), '02x')
            c.create_oval(
                270 - r, 40 - r, 330 + r, 100 + r,
                outline="", fill=""
            )

        # Car body
        c.create_rounded_rectangle = lambda x1, y1, x2, y2, r, **kw: c.create_polygon(
            x1 + r, y1,
            x2 - r, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2 - r,
            x1, y1 + r,
            smooth=True, **kw
        )

        # Car silhouette
        c.create_rectangle(200, 90, 400, 130, fill=CLR["primary"], outline="")
        c.create_polygon(
            220, 90, 250, 60, 350, 60, 380, 90,
            fill=CLR["primary_dark"], outline=""
        )
        # Windows
        c.create_polygon(255, 88, 267, 65, 295, 65, 295, 88,
                         fill="#0EA5E9", outline="")
        c.create_polygon(305, 88, 305, 65, 333, 65, 345, 88,
                         fill="#0EA5E9", outline="")
        # Wheels
        c.create_oval(215, 118, 255, 148, fill="#1F2937", outline=CLR["primary"], width=3)
        c.create_oval(345, 118, 385, 148, fill="#1F2937", outline=CLR["primary"], width=3)
        c.create_oval(227, 128, 243, 138, fill="#374151", outline="")
        c.create_oval(357, 128, 373, 138, fill="#374151", outline="")

        # Charging cable
        c.create_line(390, 110, 430, 90, fill=CLR["accent"], width=3, smooth=True)

        # Lightning bolt (animated)
        self.bolt = c.create_polygon(
            440, 60,  455, 90,  448, 90,
            460, 120, 445, 90,  452, 90,
            fill=CLR["accent"], outline=CLR["accent_dark"], width=1
        )

        # "EV" text badge
        c.create_oval(158, 75, 198, 115, fill=CLR["secondary"], outline="")
        c.create_text(178, 95, text="EV", fill="white",
                      font=("Segoe UI", 14, "bold"))

    # ------------------------------------------------------------------
    def _start_animation(self) -> None:
        thread = threading.Thread(target=self._run_loading, daemon=True)
        thread.start()
        self._animate_bolt()

    def _run_loading(self) -> None:
        messages = [
            (0,  "Initialising system..."),
            (15, "Loading database..."),
            (30, "Connecting to services..."),
            (50, "Loading charging stations..."),
            (70, "Preparing dashboard..."),
            (85, "Almost ready..."),
            (95, "Welcome!"),
        ]
        msg_idx = 0
        step_delay = self.DURATION / self.BAR_STEPS

        for i in range(self.BAR_STEPS + 1):
            if self._cancelled:
                return
            time.sleep(step_delay)
            self._progress = i / self.BAR_STEPS

            # Update message
            if msg_idx < len(messages) - 1:
                if i >= messages[msg_idx + 1][0]:
                    msg_idx += 1

            try:
                self.after(0, self._update_bar,
                           self._progress, messages[msg_idx][1])
            except Exception:
                return

        # Done
        time.sleep(0.3)
        try:
            self.after(0, self._finish)
        except Exception:
            pass

    def _update_bar(self, value: float, message: str) -> None:
        if self._cancelled:
            return
        try:
            self.progress_bar.set(value)
            self.status_label.configure(text=message)
            self.pct_label.configure(text=f"{int(value * 100)}%")
        except Exception:
            pass

    def _animate_bolt(self) -> None:
        """Pulse the lightning bolt opacity/colour."""
        if self._cancelled:
            return
        try:
            colors = [CLR["accent"], "#FCD34D", CLR["accent_dark"], CLR["accent"]]
            t      = int(time.time() * 4) % len(colors)
            self.canvas.itemconfig(self.bolt, fill=colors[t])
            self.after(150, self._animate_bolt)
        except Exception:
            pass

    def _finish(self) -> None:
        self._cancelled = True
        self.destroy()
        if self.on_complete:
            self.on_complete()
