import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer
from datetime import datetime

from jarvis.ui.main_window import MainWindow
from jarvis.ui.settings_panel import SettingsPanel
from jarvis.ui.tray_icon import TrayIcon
from jarvis.ui.hotkey_manager import HotkeyManager
from jarvis.ui.mini_widget import MiniWidget

from jarvis.core.chat_session import ChatSession
from jarvis.core.command_parser import CommandParser
from jarvis.core.crash_guard import crash_guard
from jarvis.core.event_bus import EventBus

from jarvis.memory.memory_manager import MemoryManager
from jarvis.memory.preferences_repo import PreferencesRepo

from jarvis.voice.speech_to_text import SpeechToText
from jarvis.voice.text_to_speech import TextToSpeech
from jarvis.voice.audio_worker import AudioWorker
from jarvis.voice.push_to_talk import PushToTalk

from jarvis.workload.session_timer import SessionTimer
from jarvis.workload.error_burst_detector import ErrorBurstDetector
from jarvis.workload.nudge_system import NudgeSystem
from jarvis.workload.frustration_keywords import contains_frustration

from jarvis.behavior.suggestion_engine import SuggestionEngine
from jarvis.behavior.activity_logger import ActivityLogger

@crash_guard
def main():
    app = QApplication(sys.argv)
    
    # 1. Initialize Core Infrastructure
    mm = MemoryManager()
    prefs = PreferencesRepo(mm)
    event_bus = EventBus()
    
    # 2. Initialize Workload & Behavior
    session_timer = SessionTimer()
    burst_detector = ErrorBurstDetector()
    nudge_system = NudgeSystem(mm)
    suggestion_engine = SuggestionEngine(mm, event_bus)
    activity_logger = ActivityLogger(mm)
    
    # 3. Initialize AI/Chat layers
    session = ChatSession() # Doesn't take mm in its current constructor
    parser = CommandParser()
    
    # 4. Initialize Voice
    stt_engine = None
    tts_engine = None
    audio_worker = None
    ptt = None
    
    # 5. Initialize UI
    main_win = MainWindow(session, parser, tts_engine=None)
    main_win.burst_detector = burst_detector
    main_win.activity_logger = activity_logger
    main_win.suggestion_engine = suggestion_engine
    
    # We monkey-patch send_message in main_win to also do logging and checking
    original_send_message = main_win.send_message
    
    def hooked_send_message():
        text = main_win.input_field.text().strip()
        main_win.last_frustration = contains_frustration(text)
        original_send_message()
    
    main_win.send_message = hooked_send_message
    main_win.input_field.returnPressed.disconnect()
    main_win.input_field.returnPressed.connect(main_win.send_message)
    main_win.send_btn.clicked.disconnect()
    main_win.send_btn.clicked.connect(main_win.send_message)
    
    # Hook into append_chat to detect errors
    original_append_chat = main_win.append_chat
    def hooked_append_chat(sender, text):
        if sender == "Jarvis" and (text.startswith("Failed") or text.startswith("Error") or "Cancelled" in text):
            burst_detector.log_error()
        original_append_chat(sender, text)
    main_win.append_chat = hooked_append_chat
    
    def setup_voice():
        nonlocal stt_engine, tts_engine, audio_worker, ptt
        voice_enabled = prefs.get("voice_enabled", "false").lower() == "true"
        
        if voice_enabled and not audio_worker:
            stt_engine = SpeechToText()
            tts_engine = TextToSpeech()
            audio_worker = AudioWorker(stt_engine)
            ptt = PushToTalk(on_press=audio_worker.start_recording, on_release=audio_worker.stop_recording)
            main_win.tts_engine = tts_engine
            audio_worker.transcription_ready.connect(main_win.handle_voice_input)
                
        elif not voice_enabled and audio_worker:
            audio_worker.stop_recording()
            audio_worker.quit()
            audio_worker.wait()
            ptt = None
            audio_worker = None
            stt_engine = None
            main_win.tts_engine = None
            
    setup_voice()
    
    # Create MiniWidget
    def handle_mini_submit(text):
        main_win.input_field.setText(text)
        main_win.send_message()
        
    mini_widget = MiniWidget(handle_mini_submit)
    
    def on_open():
        main_win.show()
        main_win.activateWindow()
        
    def on_mini():
        mini_widget.show()
        mini_widget.activateWindow()
        
    def on_settings():
        settings = SettingsPanel(mm, on_save_callback=setup_voice)
        settings.exec()
        
    def on_quit():
        tray.stop()
        hotkey_mgr.stop()
        mini_hotkey_mgr.stop()
        app.quit()
        
    tray = TrayIcon(on_open, on_settings, on_quit)
    tray.run_detached()
    
    hotkey_mgr = HotkeyManager(callback=on_open)
    hotkey_mgr.start()
    
    mini_hotkey_mgr = HotkeyManager(callback=on_mini, hotkey="ctrl+alt+m")
    mini_hotkey_mgr.start()
    
    app.setQuitOnLastWindowClosed(False)
    
    # 6. Periodic Checks
    def periodic_checks():
        # Workload Nudges
        frustrated = getattr(main_win, 'last_frustration', False)
        nudge_system.check_and_nudge(session_timer, burst_detector, frustrated)
        main_win.last_frustration = False # Reset
        
        # Suggestions (EventBus driven check)
        suggestion_engine.get_suggestions()
        
    timer = QTimer()
    timer.timeout.connect(periodic_checks)
    timer.start(5 * 60 * 1000) # Every 5 minutes
    
    # 7. EventBus Subscriptions
    def show_suggestion(data):
        suggestion_text = data.get("text", "")
        row_id = data.get("id")
        action = data.get("action")
        
        box = QMessageBox()
        box.setWindowTitle("Jarvis Suggestion")
        box.setText(suggestion_text)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        # We only want to show one box, but because of EventBus we might get multiple at once. 
        # This is fine for a prototype.
        if box.exec() == QMessageBox.StandardButton.No:
            suggestion_engine.dismiss_suggestion(row_id)
        else:
            suggestion_engine.accept_suggestion(row_id)
            main_win.input_field.setText(action)
            main_win.send_message()
            
    event_bus.subscribe("suggestion_ready", show_suggestion)
    
    main_win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
