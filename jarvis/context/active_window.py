import win32gui
import win32process
import psutil

def get_active_window_info() -> dict:
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None
        
        title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        
        try:
            process = psutil.Process(pid)
            app_name = process.name()
        except psutil.NoSuchProcess:
            app_name = "Unknown"
            
        return {"app_name": app_name, "title": title}
    except Exception:
        return None
