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

    def test_voice_preview(self):
        from PyQt6.QtWidgets import QPushButton
        from PyQt6.QtTest import QTest
        from types import SimpleNamespace
        import sys
        import numpy as np

        app = QApplication.instance() or QApplication([])
        audio = np.pad(
            0.2 * np.sin(2 * np.pi * 500 * np.arange(12000) / 16000), (5000, 5000)
        )
        fake = SimpleNamespace(rec=lambda *a, **k: audio)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            sys.modules, sounddevice=fake
        ):
            assistant = load_assistant()
            assistant.root = Path(tmp)
            actions = []
            assistant.open = actions.append
            w = MainWindow(assistant)
            buttons = {b.text(): b for b in w.findChildren(QPushButton)}

            def record(button):
                buttons[button].click()
                self.assertTrue(w.capture.wait(5000))
                QTest.qWait(30)

            w.input_field.setText("Open Calculator")
            record("Teach phrase")
            w.input_field.clear()
            record("Listen · 3s")
            self.assertEqual(w.input_field.text(), "Open Calculator")
            self.assertEqual(actions, [])
            w.send_btn.click()
            self.assertEqual(actions, ["calculator"])
            w.deleteLater()
