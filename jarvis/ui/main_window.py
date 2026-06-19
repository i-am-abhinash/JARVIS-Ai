from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget, QTextEdit, QLineEdit, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt, pyqtSignal
from jarvis.core.chat_session import ChatSession
from jarvis.core.command_parser import CommandParser
from jarvis.system.app_launcher import launch_app
from jarvis.system.file_manager import open_folder
from jarvis.system.web_actions import search_web
from jarvis.system.process_manager import kill_process
from jarvis.system.screen_automation import take_screenshot

class MainWindow(QMainWindow):
    def __init__(self, session: ChatSession, parser: CommandParser):
        super().__init__()
        self.session = session
        self.parser = parser
        self.setWindowTitle("Jarvis AI")
        self.resize(500, 700)
        
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)
        
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_field)
        
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)
        
        layout.addLayout(input_layout)
        self.setCentralWidget(central_widget)
        
    def send_message(self):
        text = self.input_field.text().strip()
        if not text: return
        self.input_field.clear()
        
        self.append_chat("You", text)
        commands = self.parser.parse(text)
        
        if len(commands) == 1 and commands[0]["action"] == "chat":
            self.session.add_user_message(text)
            try:
                response = self.session.get_response()
            except Exception as e:
                response = f"Error communicating with AI backend: {str(e)}\n\nPlease ensure Ollama is installed or configure an API key in the settings."
            self.append_chat("Jarvis", response)
            return
            
        self.session.add_user_message(text)
        for cmd in commands:
            action = cmd["action"]
            target = cmd["target"]
            if action == "open":
                res = open_folder(target) if "folder" in target else launch_app(target)
                self.append_chat("Jarvis", res)
                self.session.add_assistant_message(res)
            elif action == "search":
                res = search_web(target)
                self.append_chat("Jarvis", res)
                self.session.add_assistant_message(res)
            elif action == "delete":
                res = kill_process(target)
                self.append_chat("Jarvis", res)
                self.session.add_assistant_message(res)
            elif action == "screenshot":
                res = take_screenshot()
                self.append_chat("Jarvis", res)
                self.session.add_assistant_message(res)
                
    def append_chat(self, sender, text):
        self.chat_display.append(f"<b>{sender}:</b> {text}")
        
    def closeEvent(self, event):
        event.ignore()
        self.hide()
