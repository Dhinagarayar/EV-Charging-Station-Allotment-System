"""
ui/history.py - Charging History Screen
EV Charging Station Allotment System
Linked-list backed history table with PDF/Excel export.
"""
import customtkinter as ctk
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.theme import CLR, FONT
import auth, database as db, payment as pay
from models.dsa import ChargingHistoryLinkedList


class HistoryPage(ctk.CTkFrame):
    def __init__(self, parent, navigate_callback):
        super().__init__(parent, fg_color=CLR["bg"], corner_radius=0)
        self.navigate = navigate_callback
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=CLR["sidebar"],
                           corner_radius=0, height=64)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        ctk.CTkLabel(hdr, text="📜  Charging History",
                     font=FONT["h3"],
                     text_color=CLR["text_white"]).pack(side="left", padx=20, pady=16)

        uid     = (auth.get_current_user() or {}).get("UserID")
        history = db.get_history_by_user(uid) if uid else []

        # Build linked list (DSA demo)
        ll = ChargingHistoryLinkedList()
        for record in history:
            ll.prepend(record)

        # Summary stats
        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="ew", padx=20, pady=12)
        for i in range(4):
            stats.grid_columnconfigure(i, weight=1)

        total_energy = ll.total_energy()
        total_cost   = ll.total_cost()

        self._stat_chip(stats, "📜", "Total Sessions",   str(ll.size()), 0)
        self._stat_chip(stats, "⚡", "Total Energy",
                        f"{total_energy:.2f} kWh", 1)
        self._stat_chip(stats, "💰", "Total Spent",
                        f"₹{total_cost:.2f}", 2)
        self._stat_chip(stats, "⏱",  "Avg per Session",
                        f"₹{total_cost/max(ll.size(),1):.2f}", 3)

        # Export + filter bar
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", padx=20)
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render(
            self._filter_records(ll.to_list())))
        ctk.CTkEntry(bar, textvariable=self.search_var,
                     placeholder_text="🔍 Search by station...",
                     height=36, corner_radius=18, width=220,
                     font=FONT["body"]).pack(side="left", padx=(0, 12))

        for text, cmd in [
            ("📄  Export PDF",   lambda: self._export("pdf", uid)),
            ("📊  Export Excel", lambda: self._export("excel", uid)),
        ]:
            ctk.CTkButton(bar, text=text, height=36, corner_radius=10,
                          fg_color=CLR["secondary"],
                          hover_color=CLR["secondary_dk"],
                          font=FONT["small"],
                          command=cmd).pack(side="left", padx=4)

        self.export_msg = ctk.CTkLabel(bar, text="", font=FONT["tiny"],
                                       text_color=CLR["success"])
        self.export_msg.pack(side="left", padx=8)

        # Table
        scroll = ctk.CTkScrollableFrame(self, fg_color=CLR["bg"])
        scroll.grid(row=3, column=0, sticky="nsew", padx=20, pady=8)
        self.grid_rowconfigure(3, weight=1)
        self._table_frame = scroll

        self._all_records = ll.to_list()
        self._render(self._all_records)

    def _stat_chip(self, parent, icon, label, val, col) -> None:
        chip = ctk.CTkFrame(parent, fg_color=CLR["bg_card"],
                            corner_radius=12,
                            border_width=1, border_color=CLR["border"])
        chip.grid(row=0, column=col, padx=8, pady=4, sticky="ew")
        ctk.CTkLabel(chip, text=icon, font=("Segoe UI Emoji", 22),
                     text_color=CLR["primary"]).pack(pady=(12, 0))
        ctk.CTkLabel(chip, text=val, font=FONT["h3"],
                     text_color=CLR["text"]).pack()
        ctk.CTkLabel(chip, text=label, font=FONT["tiny"],
                     text_color=CLR["text_muted"]).pack(pady=(0, 12))

    def _filter_records(self, records):
        q = self.search_var.get().strip().lower()
        if not q:
            return records
        return [r for r in records if q in r.get("StationName", "").lower()]

    def _render(self, records) -> None:
        for w in self._table_frame.winfo_children():
            w.destroy()

        if not records:
            ctk.CTkLabel(self._table_frame,
                         text="No history records found.",
                         font=FONT["body"],
                         text_color=CLR["text_muted"]).pack(pady=30)
            return

        cols = ["#", "Booking ID", "Station", "Date",
                "Energy (kWh)", "Cost (₹)", "Duration (hrs)"]
        hdr_f = ctk.CTkFrame(self._table_frame, fg_color=CLR["primary"],
                              corner_radius=8)
        hdr_f.pack(fill="x", pady=(0, 4))
        for i, h in enumerate(cols):
            hdr_f.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(hdr_f, text=h, font=FONT["small"],
                         text_color="white").grid(row=0, column=i,
                                                   padx=8, pady=8, sticky="w")

        for idx, r in enumerate(records):
            bg   = CLR["bg_card"] if idx % 2 == 0 else CLR["bg"]
            row_f = ctk.CTkFrame(self._table_frame, fg_color=bg, corner_radius=6)
            row_f.pack(fill="x", pady=2)
            vals = [
                str(idx + 1),
                f"#{r.get('BookingID', '—')}",
                r.get("StationName", "")[:22],
                r.get("Date", "")[:10],
                f"{r.get('EnergyConsumed', 0):.3f}",
                f"₹{r.get('Cost', 0):.2f}",
                f"{r.get('Duration', 0):.2f}",
            ]
            for i, v in enumerate(vals):
                row_f.grid_columnconfigure(i, weight=1)
                ctk.CTkLabel(row_f, text=v, font=FONT["tiny"],
                             text_color=CLR["text"]).grid(row=0, column=i,
                                                           padx=8, pady=7, sticky="w")

    def _export(self, fmt: str, uid: int) -> None:
        if fmt == "pdf":
            ok, path = pay.export_history_pdf(uid)
        else:
            ok, path = pay.export_history_excel(uid)
        if ok:
            self.export_msg.configure(
                text=f"✅ Saved: {os.path.basename(path)}",
                text_color=CLR["success"])
            try:
                os.startfile(path)
            except Exception:
                pass
        else:
            self.export_msg.configure(text=f"⚠  {path}",
                                       text_color=CLR["error"])
