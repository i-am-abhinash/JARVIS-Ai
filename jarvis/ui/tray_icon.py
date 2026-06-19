import pystray
from PIL import Image, ImageDraw
from typing import Callable

def create_image():
    image = Image.new('RGB', (64, 64), color = (0, 0, 0))
    dc = ImageDraw.Draw(image)
    dc.rectangle((16, 16, 48, 48), fill=(0, 128, 255))
    return image

class TrayIcon:
    def __init__(self, on_open: Callable, on_settings: Callable, on_quit: Callable):
        self.menu = pystray.Menu(
            pystray.MenuItem("Open", lambda: on_open()),
            pystray.MenuItem("Settings", lambda: on_settings()),
            pystray.MenuItem("Quit", lambda: on_quit())
        )
        self.icon = pystray.Icon("Jarvis", create_image(), "Jarvis AI", self.menu)
        
    def run_detached(self):
        import threading
        t = threading.Thread(target=self.icon.run, daemon=True)
        t.start()
        
    def stop(self):
        self.icon.stop()
