import sys
from PyQt6.QtWidgets import QApplication
from jarvis.ui.main_window import MainWindow
from jarvis.ui.settings_panel import SettingsPanel
from jarvis.ui.tray_icon import TrayIcon
from jarvis.ui.hotkey_manager import HotkeyManager
from jarvis.core.chat_session import ChatSession
from jarvis.core.command_parser import CommandParser
from jarvis.core.crash_guard import crash_guard
from PyQt6.QtWidgets import QMessageBox

def confirm_action(prompt: str) -> bool:
    # Minimal message box for confirmation in GUI
    box = QMessageBox()
    box.setWindowTitle("Jarvis Confirmation")
    box.setText(prompt)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    return box.exec() == QMessageBox.StandardButton.Yes

@crash_guard
def main():
    app = QApplication(sys.argv)
    
    session = ChatSession()
    parser = CommandParser(confirm_callback=confirm_action)
    
    main_win = MainWindow(session, parser)
    
    def on_open():
        main_win.show()
        main_win.activateWindow()
        
    def on_settings():
        settings = SettingsPanel()
        settings.exec()
        
    def on_quit():
        tray.stop()
        hotkey_mgr.stop()
        app.quit()
        
    tray = TrayIcon(on_open, on_settings, on_quit)
    tray.run_detached()
    
    hotkey_mgr = HotkeyManager(callback=on_open)
    hotkey_mgr.start()
    
    app.setQuitOnLastWindowClosed(False)
    
    main_win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
