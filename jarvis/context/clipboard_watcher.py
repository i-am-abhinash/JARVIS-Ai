import pyperclip

def get_clipboard_content() -> str:
    """Reads clipboard on request only. Never auto-captured."""
    try:
        return pyperclip.paste()
    except Exception:
        return ""
