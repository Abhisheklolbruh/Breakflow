import threading
import time

class SystemMonitor:
    """
    Optional Windows foreground-window monitor.
    Detects full-screen foreground applications and can pause the reminder timer.
    It deliberately does not record keystrokes, screenshots, or user content.
    """
    def __init__(self, db, settings, callback):
        self.db = db
        self.settings = settings
        self.callback = callback
        self.running = False
        self.thread = None
        self.last_state = None
        self._last_process = None

    def update_settings(self, settings):
        self.settings = settings

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False

    def _get_foreground_info(self):
        try:
            import win32gui
            import win32process
            import psutil
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd) or "Untitled window"
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process = psutil.Process(pid).name()
            rect = win32gui.GetWindowRect(hwnd)
            monitor = win32gui.MonitorFromWindow(hwnd, 2)
            info = win32gui.GetMonitorInfo(monitor)
            bounds = info["Monitor"]
            fullscreen = (
                rect[0] <= bounds[0] and rect[1] <= bounds[1]
                and rect[2] >= bounds[2] and rect[3] >= bounds[3]
            )
            return process, title, fullscreen
        except Exception:
            return "Unknown", "Foreground app unavailable", False

    def _run(self):
        while self.running:
            process, title, fullscreen = self._get_foreground_info()
            ignored = [p.strip().lower() for p in self.settings.get("ignored_processes", "").split(",") if p.strip()]
            is_ignored = process.lower() in ignored
            pause = self.settings.get("pause_fullscreen", True) and fullscreen and not is_ignored
            state = "paused for full-screen app" if pause else "monitoring normally"
            detail = process
            if state != self.last_state or process != self._last_process:
                try:
                    self.callback(state, detail)
                except Exception:
                    pass
                self.db.log_event("monitor_state", f"{state}: {process} — {title[:120]}")
                self.last_state = state
                self._last_process = process
            time.sleep(3)
