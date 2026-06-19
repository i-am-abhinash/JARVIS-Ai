import winreg
import sys
import os

class StartupRegistry:
    @staticmethod
    def _get_key_path():
        return r"Software\Microsoft\Windows\CurrentVersion\Run"
        
    @staticmethod
    def _get_app_path():
        if getattr(sys, 'frozen', False):
            return sys.executable
        return f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'

    @staticmethod
    def enable_startup():
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, StartupRegistry._get_key_path(), 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, "JarvisAI", 0, winreg.REG_SZ, StartupRegistry._get_app_path())
            winreg.CloseKey(key)
            return True
        except Exception:
            return False

    @staticmethod
    def disable_startup():
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, StartupRegistry._get_key_path(), 0, winreg.KEY_SET_VALUE)
            winreg.DeleteValue(key, "JarvisAI")
            winreg.CloseKey(key)
            return True
        except Exception:
            return False
            
    @staticmethod
    def is_enabled():
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, StartupRegistry._get_key_path(), 0, winreg.KEY_READ)
            val, _ = winreg.QueryValueEx(key, "JarvisAI")
            winreg.CloseKey(key)
            return val == StartupRegistry._get_app_path()
        except FileNotFoundError:
            return False
