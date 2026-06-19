from datetime import datetime
from jarvis.context.active_window import get_active_window_info
from jarvis.context.clipboard_watcher import get_clipboard_content
from jarvis.memory.preferences_repo import PreferencesRepo
from jarvis.memory.memory_manager import MemoryManager

def get_context() -> dict:
    mm = MemoryManager()
    prefs = PreferencesRepo(mm)
    privacy_mode = prefs.get("privacy_mode", "false").lower() == "true"
    
    if privacy_mode:
        return {
            "active_app": None,
            "window_title": None,
            "clipboard": None,
            "time_of_day": datetime.now().strftime("%I:%M %p"),
            "recent_commands": [],
            "privacy_mode": True
        }
        
    window_info = get_active_window_info() or {"app_name": "Unknown", "title": "Unknown"}
    
    recent_commands = []
    try:
        rows = mm.execute("SELECT content FROM conversations WHERE role = 'user' ORDER BY timestamp DESC LIMIT 3")
        recent_commands = [row["content"] for row in rows]
    except Exception:
        pass
        
    return {
        "active_app": window_info["app_name"],
        "window_title": window_info["title"],
        "clipboard": get_clipboard_content(),
        "time_of_day": datetime.now().strftime("%I:%M %p"),
        "recent_commands": recent_commands,
        "privacy_mode": False
    }
