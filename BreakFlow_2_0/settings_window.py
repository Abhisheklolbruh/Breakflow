import customtkinter as ctk
from tkinter import filedialog

class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, parent, db, settings, on_save):
        super().__init__(parent)
        self.db = db
        self.settings = settings.copy()
        self.on_save = on_save
        self.title("BreakFlow Settings")
        self.geometry("480x560")
        self.configure(fg_color="#211A17")
        self.transient(parent)
        self.grab_set()

        ctk.CTkLabel(self, text="Settings", font=("Segoe UI", 24, "bold"),
                     text_color="#F5E9DF").pack(anchor="w", padx=24, pady=(22, 12))
        form = ctk.CTkFrame(self, fg_color="#332720", corner_radius=14)
        form.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        self.break_entry = self._entry(form, "Break interval (minutes)", settings["break_minutes"])
        self.snooze_entry = self._entry(form, "Snooze duration (minutes)", settings["snooze_minutes"])
        self.max_entry = self._entry(form, "Maximum snoozes (Intense Mode)", settings["max_snoozes"])

        ctk.CTkLabel(form, text="Alarm sound (optional WAV file)", text_color="#E6D7CC").pack(anchor="w", padx=18, pady=(12, 4))
        sound_row = ctk.CTkFrame(form, fg_color="transparent")
        sound_row.pack(fill="x", padx=18)
        self.sound_entry = ctk.CTkEntry(sound_row)
        self.sound_entry.pack(side="left", fill="x", expand=True)
        self.sound_entry.insert(0, settings.get("alarm_path", ""))
        ctk.CTkButton(sound_row, text="Browse", width=80, command=self._browse).pack(side="left", padx=(8, 0))

        self.intense = self._switch(form, "Intense Mode", settings["intense_mode"])
        self.fullscreen = self._switch(form, "Pause reminders during full-screen apps", settings["pause_fullscreen"])
        self.battery = self._switch(form, "Pause reminders on battery saver (reserved)", settings["pause_on_battery"])
        self.sound = self._switch(form, "Enable reminder sound", settings["reminder_sound"])

        self.ignored_entry = self._entry(form, "Ignored process names (comma-separated)", settings["ignored_processes"])
        self.error = ctk.CTkLabel(form, text="", text_color="#FF7777")
        self.error.pack(pady=(8, 0))
        ctk.CTkButton(self, text="Save settings", command=self._save,
                      fg_color="#A66D45", hover_color="#875637", height=40).pack(fill="x", padx=20, pady=(0, 18))

    def _entry(self, parent, label, value):
        ctk.CTkLabel(parent, text=label, text_color="#E6D7CC").pack(anchor="w", padx=18, pady=(10, 3))
        entry = ctk.CTkEntry(parent)
        entry.pack(fill="x", padx=18)
        entry.insert(0, str(value))
        return entry

    def _switch(self, parent, label, value):
        switch = ctk.CTkSwitch(parent, text=label, progress_color="#A66D45")
        switch.pack(anchor="w", padx=18, pady=7)
        if value:
            switch.select()
        return switch

    def _browse(self):
        path = filedialog.askopenfilename(filetypes=[("WAV audio", "*.wav")])
        if path:
            self.sound_entry.delete(0, "end")
            self.sound_entry.insert(0, path)

    def _save(self):
        try:
            break_minutes = int(self.break_entry.get())
            snooze_minutes = int(self.snooze_entry.get())
            max_snoozes = int(self.max_entry.get())
            if min(break_minutes, snooze_minutes, max_snoozes) <= 0:
                raise ValueError
        except ValueError:
            self.error.configure(text="Enter positive whole numbers for all time values.")
            return

        settings = {
            "break_minutes": break_minutes,
            "snooze_minutes": snooze_minutes,
            "max_snoozes": max_snoozes,
            "alarm_path": self.sound_entry.get().strip(),
            "intense_mode": bool(self.intense.get()),
            "pause_fullscreen": bool(self.fullscreen.get()),
            "pause_on_battery": bool(self.battery.get()),
            "reminder_sound": bool(self.sound.get()),
            "ignored_processes": self.ignored_entry.get().strip()
        }
        self.db.save_settings(settings)
        self.on_save(self.db.get_settings())
        self.destroy()
