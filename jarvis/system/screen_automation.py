import pyautogui
from pathlib import Path

def take_screenshot() -> str:
    try:
        log_dir = Path("data/logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / "screenshot.png"
        pyautogui.screenshot(str(path))
        return f"Screenshot saved to {path}"
    except Exception as e:
        return f"Screenshot failed. Error: {str(e)}"
