import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply


class FakeModel:
    def respond(self, request):
        return ModelReply(dict(request.preferences).get("verbosity", "default"), "test-1")


class BrokenModel:
    def respond(self, request):
        raise RuntimeError("backend failed")


class AdaptiveCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "adaptive.db"
        self.store = ExperienceStore(self.path)

    def test_unavailable_model(self):
        turn = AdaptiveCore(self.store).handle("hello")
        self.assertEqual(turn.status, "model_unavailable")
        with self.assertRaises(ValueError):
            self.store.feedback(turn.id, True)

    def test_preferences_persist_and_reach_model(self):
        self.store.set_preference("verbosity", "detailed")
        reopened = ExperienceStore(self.path)
        turn = AdaptiveCore(reopened, FakeModel()).handle("hello")
        self.assertEqual((turn.status, turn.text, turn.model_version),
                         ("answered", "detailed", "test-1"))

    def test_feedback_counts_and_revision(self):
        turn = AdaptiveCore(self.store, FakeModel()).handle("hello")
        self.store.feedback(turn.id, True)
        self.assertEqual(ExperienceStore(self.path).feedback_counts(), (1, 0))
        self.store.feedback(turn.id, False)
        self.assertEqual(self.store.feedback_counts(), (0, 1))

    def test_error_is_not_answer(self):
        turn = AdaptiveCore(self.store, BrokenModel()).handle("hello")
        self.assertEqual(turn.status, "model_error")
        self.assertIsNone(turn.model_version)

    def test_rejects_unapproved_preferences_and_empty_input(self):
        with self.assertRaises(ValueError):
            self.store.set_preference("permission", "admin")
        with self.assertRaises(ValueError):
            AdaptiveCore(self.store).handle("  ")


if __name__ == "__main__":
    unittest.main()
