from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLineEdit
from PyQt6.QtCore import Qt
from typing import Callable

class MiniWidget(QWidget):
    def __init__(self, on_submit: Callable[[str], None]):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.resize(300, 40)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Jarvis (Type here)...")
        self.input_field.returnPressed.connect(lambda: self._handle_submit(on_submit))
        layout.addWidget(self.input_field)
        
    def _handle_submit(self, on_submit):
        text = self.input_field.text()
        self.input_field.clear()
        self.hide()
        on_submit(text)
