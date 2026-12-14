import time

class BreakScheduler:
    """Tkinter-main-thread scheduler. Uses monotonic time to avoid clock changes."""
    def __init__(self, app, db, callback):
        self.app = app
        self.db = db
        self.callback = callback
        self.settings = db.get_settings()
        self.deadline = None
        self.after_id = None
        self.paused = False
        self.snooze_count = 0
        self.monitor_paused = False
        self.saved_remaining = None

    def start(self):
        self._schedule(self.settings["break_minutes"] * 60)

    def _schedule(self, seconds):
        self.deadline = time.monotonic() + seconds
        self.paused = False
        self.monitor_paused = False
        self.saved_remaining = None
        if self.after_id:
            self.app.after_cancel(self.after_id)
        self.after_id = self.app.after(seconds * 1000, self._fire)

    def _fire(self):
        self.after_id = None
        if not self.paused:
            self.callback()

    def remaining_seconds(self):
        if self.monitor_paused and self.saved_remaining is not None:
            return max(0, self.saved_remaining)
        if self.deadline is None or self.paused:
            return 0
        return max(0, int(self.deadline - time.monotonic()))

    def pause_for_monitor(self):
        if self.monitor_paused or self.paused:
            return
        self.saved_remaining = self.remaining_seconds()
        self.monitor_paused = True
        if self.after_id:
            self.app.after_cancel(self.after_id)
            self.after_id = None

    def resume_from_monitor(self):
        if not self.monitor_paused:
            return
        remaining = self.saved_remaining
        self.saved_remaining = None
        self.monitor_paused = False
        self._schedule(max(1, remaining or 1))

    def pause_for_break(self):
        self.paused = True
        if self.after_id:
            self.app.after_cancel(self.after_id)
            self.after_id = None

    def resume_after_break(self):
        self.snooze_count = 0
        self._schedule(self.settings["break_minutes"] * 60)

    def snooze(self):
        self.snooze_count += 1
        delay = self.settings["snooze_minutes"] * 60
        if self.settings["intense_mode"]:
            delay = max(60, delay // 2)
        max_snoozes = self.settings["max_snoozes"]
        if self.settings["intense_mode"] and self.snooze_count > max_snoozes:
            delay = 60
        self._schedule(delay)

    def update_settings(self, settings):
        self.settings = settings
        self._schedule(settings["break_minutes"] * 60)

    def stop(self):
        if self.after_id:
            self.app.after_cancel(self.after_id)
            self.after_id = None
