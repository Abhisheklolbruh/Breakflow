import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from database import Database
from scheduler import BreakScheduler
from tray import TrayController
from monitor import SystemMonitor
from settings_window import SettingsWindow
from history_window import HistoryWindow

APP_NAME = "BreakFlow"
APP_VERSION = "2.0.0"

def resource_path(relative_path: str) -> str:
    """Resolve bundled assets when running normally or from a PyInstaller bundle."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


class BreakFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("760x560")
        self.minsize(700, 520)
        self.configure(fg_color="#211A17")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.db = Database()
        self.settings = self.db.get_settings()
        self.scheduler = BreakScheduler(self, self.db, self.on_break_due)
        self.monitor = SystemMonitor(self.db, self.settings, self.on_monitor_update)
        self.tray = None
        self.break_window = None
        self._closing = False
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.scheduler.start()
        self.monitor.start()
        self._refresh_dashboard()
        self.after(1000, self._tick_clock)

        try:
            self.tray = TrayController(
                on_show=lambda: self.after(0, self.show_window),
                on_settings=lambda: self.after(0, self.open_settings),
                on_break=lambda: self.after(0, self.on_break_due),
                on_exit=lambda: self.after(0, self.exit_app),
                icon_path=resource_path("Assets/icon.png")
            )
            self.tray.start()
        except Exception as exc:
            self.db.log_event("tray_error", str(exc))

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 12))
        ctk.CTkLabel(header, text="☕ BreakFlow", font=("Segoe UI", 30, "bold"),
                     text_color="#F5E9DF").pack(anchor="w")
        ctk.CTkLabel(header, text="A calmer, smarter way to manage screen breaks.",
                     font=("Segoe UI", 13), text_color="#C5B4A8").pack(anchor="w", pady=(3, 0))

        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="x", padx=24, pady=12)
        self.breaks_value = self._stat_card(cards, "BREAKS TODAY", "0")
        self.snoozes_value = self._stat_card(cards, "SNOOZES TODAY", "0")
        self.streak_value = self._stat_card(cards, "BREAK STREAK", "0 min")

        panel = ctk.CTkFrame(self, fg_color="#332720", corner_radius=18)
        panel.pack(fill="both", expand=True, padx=24, pady=(8, 18))
        ctk.CTkLabel(panel, text="Your focus session", font=("Segoe UI", 19, "bold"),
                     text_color="#F5E9DF").pack(anchor="w", padx=22, pady=(20, 4))
        self.status_label = ctk.CTkLabel(panel, text="Break reminders are active",
                     font=("Segoe UI", 13), text_color="#D6C5B8")
        self.status_label.pack(anchor="w", padx=22)
        self.countdown_label = ctk.CTkLabel(panel, text="20:00", font=("Segoe UI", 48, "bold"),
                     text_color="#E6B98A")
        self.countdown_label.pack(pady=(20, 8))
        self.monitor_label = ctk.CTkLabel(panel, text="System monitoring: starting…",
                     font=("Segoe UI", 12), text_color="#BDA99B")
        self.monitor_label.pack(pady=(0, 18))

        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.pack(pady=(0, 20))
        ctk.CTkButton(actions, text="Take a break now", command=self.on_break_due,
                      fg_color="#A66D45", hover_color="#875637", width=170).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Settings", command=self.open_settings,
                      fg_color="#594236", hover_color="#725441", width=120).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Break history", command=self.open_history,
                      fg_color="#594236", hover_color="#725441", width=130).pack(side="left", padx=6)

        footer = ctk.CTkLabel(self, text="Closing this window keeps BreakFlow running in the system tray.",
                     font=("Segoe UI", 11), text_color="#8F7D72")
        footer.pack(pady=(0, 12))

    def _stat_card(self, parent, title, value):
        card = ctk.CTkFrame(parent, fg_color="#332720", corner_radius=14)
        card.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkLabel(card, text=title, font=("Segoe UI", 10, "bold"),
                     text_color="#BDA99B").pack(anchor="w", padx=16, pady=(14, 4))
        label = ctk.CTkLabel(card, text=value, font=("Segoe UI", 25, "bold"),
                     text_color="#F5E9DF")
        label.pack(anchor="w", padx=16, pady=(0, 14))
        return label

    def _refresh_dashboard(self):
        stats = self.db.get_today_stats()
        self.breaks_value.configure(text=str(stats["completed"]))
        self.snoozes_value.configure(text=str(stats["snoozes"]))
        self.streak_value.configure(text=f'{stats["minutes"]} min')

    def _tick_clock(self):
        if self._closing:
            return
        remaining = self.scheduler.remaining_seconds()
        mins, secs = divmod(max(0, remaining), 60)
        self.countdown_label.configure(text=f"{mins:02d}:{secs:02d}")
        self.after(1000, self._tick_clock)

    def on_monitor_update(self, state, detail):
        # SystemMonitor runs on a worker thread; all Tk operations stay on the UI thread.
        if self._closing:
            return
        self.after(0, lambda: self._apply_monitor_update(state, detail))

    def _apply_monitor_update(self, state, detail):
        if self._closing:
            return
        self.monitor_label.configure(text=f"System monitoring: {state} — {detail}")
        if self.settings.get("pause_fullscreen", True):
            if state.startswith("paused"):
                self.scheduler.pause_for_monitor()
            else:
                self.scheduler.resume_from_monitor()

    def on_break_due(self):
        if self._closing:
            return
        if self.break_window and self.break_window.winfo_exists():
            self.break_window.lift()
            return
        self.scheduler.pause_for_break()
        self.db.log_event("break_started", "Break reminder displayed")
        self.break_window = ctk.CTkToplevel(self)
        self.break_window.title("Time for a break")
        self.break_window.geometry("390x250")
        self.break_window.resizable(False, False)
        self.break_window.configure(fg_color="#3B2A22")
        self.break_window.attributes("-topmost", True)
        ctk.CTkLabel(self.break_window, text="☕ Time for a break!",
                     font=("Segoe UI", 23, "bold"), text_color="white").pack(pady=(28, 8))
        ctk.CTkLabel(self.break_window, text="Look away from your screen.\nStretch, hydrate, and relax your eyes.",
                     font=("Segoe UI", 13), text_color="#E6D7CC").pack(pady=8)
        buttons = ctk.CTkFrame(self.break_window, fg_color="transparent")
        buttons.pack(pady=18)
        ctk.CTkButton(buttons, text="Done", command=self.complete_break,
                      fg_color="#A66D45", hover_color="#875637").pack(side="left", padx=6)
        ctk.CTkButton(buttons, text="Snooze", command=self.snooze_break,
                      fg_color="#594236", hover_color="#725441").pack(side="left", padx=6)
        self.break_window.protocol("WM_DELETE_WINDOW", self.snooze_break)
        self._play_alarm()

    def _play_alarm(self):
        try:
            import winsound
            alarm = self.settings.get("alarm_path", "")
            if alarm and os.path.isfile(alarm):
                winsound.PlaySound(alarm, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
            else:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

    def _stop_alarm(self):
        try:
            import winsound
            winsound.PlaySound(None, 0)
        except Exception:
            pass

    def complete_break(self):
        self._stop_alarm()
        if self.break_window and self.break_window.winfo_exists():
            self.break_window.destroy()
        self.break_window = None
        self.db.record_break("completed")
        self.db.log_event("break_completed", "User completed a break")
        self.scheduler.resume_after_break()
        self._refresh_dashboard()

    def snooze_break(self):
        self._stop_alarm()
        if self.break_window and self.break_window.winfo_exists():
            self.break_window.destroy()
        self.break_window = None
        self.db.record_break("snoozed")
        self.db.log_event("break_snoozed", "User snoozed a break")
        self.scheduler.snooze()
        self._refresh_dashboard()

    def on_settings_saved(self, new_settings):
        self.settings = new_settings
        self.monitor.update_settings(new_settings)
        self.scheduler.update_settings(new_settings)
        self.db.log_event("settings_updated", "Application settings updated")

    def open_settings(self):
        SettingsWindow(self, self.db, self.settings, self.on_settings_saved)

    def open_history(self):
        HistoryWindow(self, self.db)

    def hide_to_tray(self):
        self.withdraw()
        self.db.log_event("window_hidden", "Main window hidden to tray")

    def show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def exit_app(self):
        if self._closing:
            return
        if not messagebox.askyesno("Exit BreakFlow", "Are you sure you want to exit BreakFlow?"):
            return
        self._closing = True
        self.scheduler.stop()
        self.monitor.stop()
        self._stop_alarm()
        if self.tray:
            self.tray.stop()
        self.db.log_event("application_exit", "BreakFlow closed")
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    from single_instance import acquire_single_instance
    mutex_handle = acquire_single_instance()
    if mutex_handle is False:
        raise SystemExit(0)
    app = BreakFlowApp()
    app.mainloop()
