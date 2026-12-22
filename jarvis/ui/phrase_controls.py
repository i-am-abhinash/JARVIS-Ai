from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QMessageBox
from jarvis.core.phrase_voice import PhraseBank, RATE


class Capture(QThread):
    ready = pyqtSignal(str, str)

    def __init__(self, window, bank, label):
        super().__init__(window)
        self.bank, self.label = bank, label

    def run(self):
        try:
            import sounddevice as sd

            audio = sd.rec(
                3 * RATE, samplerate=RATE, channels=1, dtype="float32", blocking=True
            )
            if self.label is not None:
                self.bank.teach(self.label, audio)
                self.ready.emit("Saved a local voice sample. Use Listen to try it.", "")
            else:
                phrase = self.bank.recognize(audio)
                if phrase:
                    self.ready.emit("Review the phrase and press Send.", phrase)
                else:
                    self.ready.emit(
                        "No clear match. Try again or teach another sample.", ""
                    )
        except Exception as exc:
            self.ready.emit(f"Voice unavailable. {exc}", "")


def install(window, layout):
    bank = PhraseBank(window.session.root)
    row = QHBoxLayout()
    teach = QPushButton("Teach phrase")
    listen = QPushButton("Listen · 3s")
    forget = QPushButton("Forget voice")
    for button in (teach, listen, forget):
        row.addWidget(button)
    layout.addLayout(row)

    def done(message, phrase):
        if phrase:
            window.input_field.setText(phrase)
        window.append_chat("Jarvis", message)

    def enable(value):
        for widget in (listen, teach, forget, window.input_field, window.send_btn):
            widget.setEnabled(value)

    def record(training):
        label = window.input_field.text().strip()
        if training and not label:
            window.append_chat(
                "Jarvis",
                "Type the phrase first. Then click Teach phrase and speak for up to three seconds.",
            )
            return
        if not training and label:
            window.append_chat("Jarvis", "Clear the input field before listening.")
            return
        if not training and not bank.path.exists():
            window.append_chat(
                "Jarvis",
                "Teach a phrase first. This microphone recognizes only saved phrases.",
            )
            return
        enable(False)
        window.append_chat("Jarvis", "Recording for three seconds…")
        worker = Capture(window, bank, label if training else None)
        window.capture = worker
        worker.ready.connect(done)
        worker.finished.connect(lambda: enable(True))
        worker.start()

    def clear():
        if (
            QMessageBox.question(
                window,
                "Forget voice",
                "Delete all enrolled phrases and voice features?",
            )
            == QMessageBox.StandardButton.Yes
        ):
            try:
                bank.path.unlink(missing_ok=True)
            except OSError as e:
                window.append_chat("Jarvis", str(e))
            else:
                window.append_chat("Jarvis", "Voice samples cleared.")

    teach.clicked.connect(lambda: record(True))
    listen.clicked.connect(lambda: record(False))
    forget.clicked.connect(clear)
