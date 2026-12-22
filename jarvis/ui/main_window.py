from PyQt6.QtWidgets import (
    QMainWindow,
    QVBoxLayout,
    QWidget,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QHBoxLayout,
    QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
import html
import re

from datetime import datetime


class MainWindow(QMainWindow):
    def __init__(self, session, parser=None, tts_engine=None):
        super().__init__()
        self.session = session
        self.parser = parser
        self.tts_engine = tts_engine
        self.activity_logger = None
        self.suggestion_engine = None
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
        from jarvis.ui.phrase_controls import install
        install(self, layout)
        self.setCentralWidget(central_widget)

    def handle_voice_input(self, text: str):
        self.input_field.setText(text)
        self.send_message()

    def send_message(self):
        text = self.input_field.text().strip()
        if not text:
            return
        self.input_field.clear()

        self.append_chat("You", text)
        try:
            result = self.dispatch(text)
        except (ValueError, OSError, RuntimeError) as exc:
            result = f"Failed to complete the request. {exc}"
        self.append_chat("Jarvis", result)
        self.input_field.setPlaceholderText(
            "Taking notes — type stop dictation to finish"
            if self.session.dictating
            else "Ask Jarvis or type help"
        )

    def dispatch(self, text):
        if not self.session.dictating:
            match = re.fullmatch(r"(?:search|find) (.+)", text, re.I)
            if match:
                from jarvis.system.web_actions import search_web

                return search_web(match[1])
            if text.lower() in ("screenshot", "capture screen"):
                from jarvis.system.screen_automation import take_screenshot

                return take_screenshot()
            match = re.fullmatch(r"(close|kill|delete|remove) ([\w .-]+)", text, re.I)
            if match:
                from jarvis.system.process_manager import close_process, kill_process

                if (
                    QMessageBox.question(
                        self,
                        "Confirm",
                        f"End process {match[2]}?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No,
                    )
                    != QMessageBox.StandardButton.Yes
                ):
                    return "Cancelled."
                return (close_process if match[1].lower() == "close" else kill_process)(
                    match[2]
                )
        result = self.session.respond(text)
        if (
            self.activity_logger
            and self.suggestion_engine
            and result.startswith("Requested opening ")
        ):
            trigger = datetime.now().strftime("%A_%H")
            self.activity_logger.log_activity(trigger, text)
            self.suggestion_engine.process_activity(trigger, text)
        return result

    def append_chat(self, sender, text):
        self.chat_display.append(
            f"<b>{html.escape(sender)}:</b> "
            + html.escape(str(text)).replace("\n", "<br>")
        )

    def closeEvent(self, event):
        event.ignore()
        self.hide()
