import sys

def acquire_single_instance():
    if sys.platform != "win32":
        return None
    try:
        import win32event
        import win32api
        import winerror
        handle = win32event.CreateMutex(None, False, "BreakFlow_2_SingleInstance")
        if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
            return False
        return handle
    except Exception:
        # Mutex support is optional; the app can still run if pywin32 is unavailable.
        return None
