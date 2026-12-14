import customtkinter as ctk

class HistoryWindow(ctk.CTkToplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.title("BreakFlow History")
        self.geometry("620x480")
        self.configure(fg_color="#211A17")
        ctk.CTkLabel(self, text="Break history", font=("Segoe UI", 23, "bold"),
                     text_color="#F5E9DF").pack(anchor="w", padx=22, pady=18)
        tabs = ctk.CTkTabview(self, fg_color="#332720")
        tabs.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        breaks_tab = tabs.add("Breaks")
        events_tab = tabs.add("System events")
        self._fill(breaks_tab, [
            f'{r["started_at"]}   •   {r["status"].title()}   •   {r["duration_seconds"]} sec'
            for r in db.get_break_history()
        ])
        self._fill(events_tab, [
            f'{r["created_at"]}   •   {r["event_type"]}   •   {r["details"]}'
            for r in db.get_recent_events()
        ])

    def _fill(self, parent, rows):
        textbox = ctk.CTkTextbox(parent, wrap="word", fg_color="#241C18",
                                 text_color="#E6D7CC")
        textbox.pack(fill="both", expand=True, padx=8, pady=8)
        textbox.insert("1.0", "\n".join(rows) if rows else "No records yet.")
        textbox.configure(state="disabled")
