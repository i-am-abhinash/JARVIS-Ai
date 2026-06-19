import keyboard
from typing import Callable
from jarvis.utils.logger import get_logger

log = get_logger("hotkey_manager")

class HotkeyManager:
    def __init__(self, callback: Callable):
        self.callback = callback
        self.hotkey = "ctrl+alt+j"
        self._listener_thread = None
        self.running = False

    def start(self):
        try:
            keyboard.add_hotkey(self.hotkey, self.callback)
            self.running = True
        except Exception as e:
            log.warning(f"Failed to register global hotkey: {e}. Elevation may be required. Fallback to tray activation.")
            self.running = False

    def stop(self):
        if self.running:
            try:
                keyboard.remove_hotkey(self.hotkey)
            except Exception:
                pass
            self.running = False
