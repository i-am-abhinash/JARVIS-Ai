import keyboard
from typing import Callable

class PushToTalk:
    def __init__(self, on_press: Callable, on_release: Callable):
        self.on_press = on_press
        self.on_release = on_release
        self.hotkey = "right ctrl"
        self.is_pressed = False
        
        keyboard.on_press_key(self.hotkey, self._handle_press)
        keyboard.on_release_key(self.hotkey, self._handle_release)
        
    def _handle_press(self, event):
        if not self.is_pressed:
            self.is_pressed = True
            self.on_press()
            
    def _handle_release(self, event):
        if self.is_pressed:
            self.is_pressed = False
            self.on_release()
