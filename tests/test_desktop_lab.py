import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile
import unittest
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from adaptive_lab import AdaptiveLab
from jarvis.core.adaptive_runtime import AdaptiveRuntime


class DesktopLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rt=AdaptiveRuntime(Path(tmp.name),test_only=True)
        self.window=AdaptiveLab(self.rt)
        self.addCleanup(self.window.close)
        self.window.show()

    def test_no_model_request_worker(self):
        self.window.input.setPlainText('hello')
        self.window.ask()
        for _ in range(100):
            if self.window.worker is None:
                break
            QTest.qWait(20)
        self.assertIsNone(self.window.worker)
        self.assertIn('model_unavailable',self.window.output.toPlainText())
        self.assertTrue(all(b.isEnabled() for b in self.window.buttons))

    def test_clear_and_report(self):
        self.rt.remember('sorting','array',consent=True)
        self.window.input.setPlainText('sorting')
        self.window.recall()
        self.assertIn('array',self.window.output.toPlainText())
        self.window.clear_session()
        self.assertEqual(self.window.input.toPlainText(),'')
        self.assertNotIn('array',self.window.output.toPlainText())
        self.window.report()
        self.assertIn('response_availability',self.window.output.toPlainText())
        self.assertEqual(self.rt.recall('sorting')[0].value,'array')

    def test_health_and_unresolved_display(self):
        self.window.health()
        self.assertIn('"database_ok": true',self.window.output.toPlainText())
        self.window.unresolved()
        self.assertIn('No unresolved execution records.',self.window.output.toPlainText())

    def test_behaviour_profile_controls(self):
        self.window.behaviour_profile()
        self.assertIn('Behaviour learning is disabled.',self.window.output.toPlainText())
        self.rt.configure_behaviour(True,consent=True)
        self.rt.set_situation('studying')
        self.window.behaviour_profile()
        self.assertIn('"situation": "studying"',self.window.output.toPlainText())
        self.assertIn('Correct style',[button.text() for button in self.window.buttons])
