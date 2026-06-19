from PyQt6.QtWidgets import QMessageBox
from jarvis.utils.config_loader import load_config
from jarvis.memory.memory_manager import MemoryManager
from jarvis.memory.preferences_repo import PreferencesRepo
from jarvis.workload.session_timer import SessionTimer
from jarvis.workload.error_burst_detector import ErrorBurstDetector
from datetime import datetime

class NudgeSystem:
    def __init__(self, mm: MemoryManager):
        self.config = load_config()
        self.mm = mm
        self.prefs = PreferencesRepo(self.mm)
        self.quiet_hours = self.config.get("behavior", {}).get("quiet_hours", [])
        
        self.dismissals = int(self.prefs.get("nudge_dismissals", "0"))
        self.base_interval_hours = 3
        
    def _is_quiet_hours(self) -> bool:
        return datetime.now().hour in self.quiet_hours

    def check_and_nudge(self, session_timer: SessionTimer, burst_detector: ErrorBurstDetector, frustration_detected: bool):
        if self._is_quiet_hours():
            return
            
        current_interval = self.base_interval_hours + self.dismissals
        
        needs_break = False
        reason = ""
        
        if session_timer.get_session_duration().total_seconds() > (current_interval * 3600):
            needs_break = True
            reason = f"You've been working continuously for over {current_interval} hours."
            
        elif burst_detector.is_burst():
            needs_break = True
            reason = "I've detected a burst of errors or cancellations."
            
        elif frustration_detected:
            needs_break = True
            reason = "You seem a bit frustrated."
            
        if needs_break:
            self._show_nudge(reason, session_timer)
            
    def _show_nudge(self, reason: str, session_timer: SessionTimer):
        msg = QMessageBox()
        msg.setWindowTitle("Jarvis — Wellness Nudge")
        msg.setText(f"{reason} Would you like to take a short break?")
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if msg.exec() == QMessageBox.StandardButton.No:
            self.dismissals += 1
            self.prefs.set("nudge_dismissals", str(self.dismissals))
        else:
            self.dismissals = max(0, self.dismissals - 1)
            self.prefs.set("nudge_dismissals", str(self.dismissals))
            
        session_timer.reset()
