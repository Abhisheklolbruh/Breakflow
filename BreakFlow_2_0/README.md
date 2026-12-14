# BreakFlow 2.0

A Windows desktop break-management utility with configurable reminders, a system tray,
SQLite persistence, break history, and optional full-screen application detection.

## Features

- Configurable break and snooze intervals
- Optional WAV alarm
- System tray controls
- SQLite settings, break history, and event log
- Intense Mode with shorter snooze intervals and a configurable snooze limit
- Optional detection of full-screen foreground applications
- Dashboard with daily break statistics

## Requirements

Windows 10/11 and Python 3.10+ are recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Data location

The database is stored at:

`%LOCALAPPDATA%\BreakFlow\breakflow.db`

## Build a Windows executable

```powershell
pip install pyinstaller
pyinstaller --noconfirm --windowed --name BreakFlow `
  --collect-all customtkinter `
  --add-data "Assets;Assets" `
  main.py
```

The executable will be in `dist\BreakFlow\BreakFlow.exe`.

## Notes

- Add your own `Assets/icon.png` and optional WAV files if desired.
- If no icon is supplied, the system tray uses a generated fallback icon.
- Full-screen detection is best-effort and depends on Windows foreground-window information.
- Battery-saver pause is reserved in this first scaffold and is not yet implemented.
- This application does not capture keystrokes, screenshots, or typed content.
