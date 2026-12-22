import unittest, tempfile
import numpy as np
from jarvis.core.phrase_voice import PhraseBank, RATE


def tone(freq, seconds=0.45):
    x = np.arange(int(RATE * seconds)) / RATE
    return np.pad(0.2 * np.sin(2 * np.pi * x * freq), (4000, 5000))


class PhraseTests(unittest.TestCase):
    def test_recall(self):
        with tempfile.TemporaryDirectory() as folder:
            b = PhraseBank(folder)
            b.teach("one", tone(400))
            b.teach("two", tone(1700))
            self.assertEqual(PhraseBank(folder).recognize(0.7 * tone(400, 0.51)), "one")
            self.assertIsNone(b.recognize(tone(3100)))
            b.teach("duplicate", tone(400))
            self.assertIsNone(b.recognize(tone(400)))

    def test_silence(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                PhraseBank(folder).teach("x", np.zeros(RATE))
