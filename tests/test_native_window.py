import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication
from jarvis.ui.main_window import MainWindow
from jarvis.core.native_bridge import load_assistant


class WindowFlow(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, JARVIS_NATIVE_DIR=tmp
        ):
            with self.assertRaises(FileNotFoundError):
                load_assistant()

    def test_messages(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            Path, "home", return_value=Path(tmp)
        ), patch("socket.socket.connect", side_effect=AssertionError):
            assistant = load_assistant()
            assistant.root = Path(tmp)
            w = MainWindow(assistant, None)

            def send(s):
                w.input_field.setText(s)
                w.send_btn.click()

            send("Write a story about a lost violin")
            self.assertIn("lost violin", assistant.draft)
            send("Save as Word")
            self.assertTrue(assistant.last.is_file())
            send("Start dictation")
            send("search my secrets")
            self.assertTrue(assistant.draft.endswith("search my secrets"))
            send("Stop dictation")
            send("How are you?")
            self.assertIn("Jarvis", w.chat_display.toPlainText())
            w.deleteLater()
