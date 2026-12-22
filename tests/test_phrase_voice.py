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

    def test_broadband_noise(self):
        rng = np.random.default_rng(1)
        with tempfile.TemporaryDirectory() as tmp:
            b = PhraseBank(tmp)
            b.teach("one", tone(400))
            original = b.path.read_bytes()
            for _ in range(9):
                audio = np.pad(rng.normal(0, 0.1, 12000), (5000, 5000))
                with self.assertRaises(ValueError):
                    b.teach("two", audio)
                with self.assertRaises(ValueError):
                    b.recognize(audio)
            self.assertEqual(original, b.path.read_bytes())
            for factor in (0.002, 0.005, 0.01):
                sample = tone(400, 0.53)
                self.assertEqual(
                    b.recognize(sample + rng.normal(0, factor, len(sample))), "one"
                )

    def test_corrupt_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = PhraseBank(tmp)
            for invalid in ("{", "null", '{"a":[]}', '{"bad":[[[0]]]}'):
                b.path.write_text(invalid)
                with self.assertRaises(ValueError):
                    b.recognize(tone(400))
                self.assertEqual(b.path.read_text(), invalid)
