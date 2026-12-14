import os
import sqlite3
import threading
from datetime import date, datetime
from pathlib import Path

APP_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "BreakFlow"
DB_PATH = APP_DIR / "breakflow.db"

DEFAULTS = {
    "break_minutes": "20",
    "snooze_minutes": "5",
    "alarm_path": "",
    "intense_mode": "0",
    "pause_fullscreen": "1",
    "pause_on_battery": "0",
    "ignored_processes": "explorer.exe, dwm.exe",
    "reminder_sound": "1",
    "max_snoozes": "3",
}

class Database:
    def __init__(self, path=None):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(path or DB_PATH), check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self._create_tables()
        self._seed_settings()

    def _create_tables(self):
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS breaks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    duration_seconds INTEGER NOT NULL DEFAULT 0
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS activity_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    process_name TEXT,
                    window_title TEXT,
                    started_at TEXT NOT NULL,
                    ended_at TEXT
                )
            """)

    def _seed_settings(self):
        with self.connection:
            for key, value in DEFAULTS.items():
                self.connection.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (key, value)
                )

    def get_settings(self):
        rows = self.connection.execute("SELECT key, value FROM settings").fetchall()
        data = DEFAULTS.copy()
        data.update({row["key"]: row["value"] for row in rows})
        for key in ("break_minutes", "snooze_minutes", "max_snoozes"):
            try:
                data[key] = max(1, int(data[key]))
            except (TypeError, ValueError):
                data[key] = int(DEFAULTS[key])
        for key in ("intense_mode", "pause_fullscreen", "pause_on_battery", "reminder_sound"):
            data[key] = str(data.get(key, "0")) == "1"
        return data

    def save_settings(self, settings):
        with self.lock, self.connection:
            for key, value in settings.items():
                if isinstance(value, bool):
                    value = "1" if value else "0"
                self.connection.execute(
                    "INSERT INTO settings(key, value) VALUES(?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, str(value))
                )

    def record_break(self, status, duration_seconds=20):
        with self.lock, self.connection:
            self.connection.execute(
                "INSERT INTO breaks(status, started_at, duration_seconds) VALUES(?, ?, ?)",
                (status, datetime.now().isoformat(timespec="seconds"), duration_seconds)
            )

    def log_event(self, event_type, details=""):
        with self.lock, self.connection:
            self.connection.execute(
                "INSERT INTO events(event_type, details, created_at) VALUES(?, ?, ?)",
                (event_type, details, datetime.now().isoformat(timespec="seconds"))
            )

    def get_today_stats(self):
        today = date.today().isoformat()
        rows = self.connection.execute(
            "SELECT status, COUNT(*) AS count, COALESCE(SUM(duration_seconds),0) AS seconds "
            "FROM breaks WHERE date(started_at)=? GROUP BY status", (today,)
        ).fetchall()
        stats = {"completed": 0, "snoozes": 0, "minutes": 0}
        for row in rows:
            if row["status"] == "completed":
                stats["completed"] = row["count"]
                stats["minutes"] += row["seconds"] // 60
            elif row["status"] == "snoozed":
                stats["snoozes"] = row["count"]
        return stats

    def get_break_history(self, limit=100):
        return self.connection.execute(
            "SELECT status, started_at, duration_seconds FROM breaks "
            "ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

    def get_recent_events(self, limit=100):
        return self.connection.execute(
            "SELECT event_type, details, created_at FROM events ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()

    def close(self):
        self.connection.close()
