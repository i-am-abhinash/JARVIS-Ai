from PyQt6.QtWidgets import QDialog, QVBoxLayout, QCheckBox, QPushButton
from jarvis.memory.preferences_repo import PreferencesRepo
from jarvis.memory.memory_manager import MemoryManager
from jarvis.ui.startup_registry import StartupRegistry

class SettingsPanel(QDialog):
    def __init__(self, mm: MemoryManager, on_save_callback=None):
        super().__init__()
        self.setWindowTitle("Jarvis Settings")
        self.mm = mm
        self.prefs = PreferencesRepo(self.mm)
        self.on_save_callback = on_save_callback
        
        layout = QVBoxLayout(self)
        
        self.privacy_checkbox = QCheckBox("Enable Privacy Mode (disables context gathering)")
        self.privacy_checkbox.setChecked(self.prefs.get("privacy_mode", "false").lower() == "true")
        layout.addWidget(self.privacy_checkbox)
        
        self.startup_checkbox = QCheckBox("Run Jarvis at Windows Startup")
        self.startup_checkbox.setChecked(StartupRegistry.is_enabled())
        layout.addWidget(self.startup_checkbox)
        
        self.voice_checkbox = QCheckBox("Enable Voice Interaction (Push-to-Talk via Right Ctrl)")
        self.voice_checkbox.setChecked(self.prefs.get("voice_enabled", "false").lower() == "true")
        layout.addWidget(self.voice_checkbox)
        
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)
        
    def save_settings(self):
        self.prefs.set("privacy_mode", str(self.privacy_checkbox.isChecked()).lower())
        self.prefs.set("voice_enabled", str(self.voice_checkbox.isChecked()).lower())
        
        if self.startup_checkbox.isChecked():
            StartupRegistry.enable_startup()
        else:
            StartupRegistry.disable_startup()
            
        if self.on_save_callback:
            self.on_save_callback()
            
        self.accept()
