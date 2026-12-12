import json
import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
from jarvis.core.adaptive_memory import AdaptiveMemory


class RecordingModel:
    def __init__(self):
        self.calls = []
        self.fail = False

    def respond(self, request):
        self.calls.append(request)
        if self.fail:
            raise RuntimeError('unavailable')
        return ModelReply('candidate', 'test')


class ContextTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'test.db'
        self.memory = AdaptiveMemory(path)
        self.store = ExperienceStore(path)
        self.session = ContextSession()
        self.model = RecordingModel()
        self.core = AdaptiveCore(self.store, self.model, memory=self.memory,
                                 scope='local', context=self.session)

    def test_missing_topic_requires_clarification(self):
        turn = self.core.handle('continue')
        self.assertEqual(turn.status, 'clarification_required')
        self.assertEqual(self.model.calls, [])
        with self.assertRaises(ValueError):
            self.store.feedback(turn.id, True)

    def test_follow_up_recalls_topic_memory(self):
        self.memory.remember('local', 'sorting', 'array algorithms', consent=True)
        self.memory.remember('other', 'sorting', 'private', consent=True)
        self.core.handle('Explain sorting')
        self.assertEqual(self.core.handle('tell me more').status, 'answered')
        request = self.model.calls[-1]
        self.assertEqual(request.context.intent, 'follow_up')
        self.assertEqual(request.context.topic, 'sorting')
        self.assertEqual([m.value for m in request.memories], ['array algorithms'])

    def test_topic_change_and_reset(self):
        self.core.handle('Explain sorting')
        self.core.handle('Define recursion')
        self.core.handle('explain it')
        self.assertEqual(self.model.calls[-1].context.topic, 'recursion')
        self.session.clear()
        self.assertEqual(self.core.handle('next').status, 'clarification_required')

    def test_failed_turn_does_not_change_topic(self):
        self.core.handle('Explain sorting')
        self.model.fail = True
        self.assertEqual(self.core.handle('Explain recursion').status, 'model_error')
        self.model.fail = False
        self.core.handle('continue')
        self.assertEqual(self.model.calls[-1].context.topic, 'sorting')

    def test_structured_coding_request_unchanged(self):
        text = json.dumps({'name':'gcd','args':['a','b'],
                           'instruction':'find gcd','language':'python'})
        self.assertEqual(self.core.handle(text).status, 'answered')
        self.assertEqual(self.model.calls[-1].text, text)
        self.assertEqual(self.model.calls[-1].context.language, 'python')
        self.assertEqual(self.model.calls[-1].context.intent, 'coding')

    def test_invalid_structured_request(self):
        for text in ('{', '{}', '{"name":"gcd"}'):
            with self.subTest(text=text):
                self.assertEqual(self.core.handle(text).status, 'clarification_required')
        self.assertEqual(self.model.calls, [])

    def test_action_never_dispatched(self):
        self.assertEqual(self.core.handle('delete a file').status, 'clarification_required')
        self.assertEqual(self.model.calls, [])
        self.assertEqual(self.session.analyze('Explain delete commands').intent, 'information')

    def test_separate_sessions(self):
        self.core.handle('Explain sorting')
        other = AdaptiveCore(self.store, self.model, context=ContextSession())
        self.assertEqual(other.handle('continue').status, 'clarification_required')

    def test_no_implicit_memory_write(self):
        self.core.handle('Explain sorting')
        self.assertEqual(self.memory.recall('local', 'sorting'), ())

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            self.core.handle('x' * 8193)

    def test_legacy_opt_out(self):
        core = AdaptiveCore(self.store, self.model)
        self.assertEqual(core.handle('continue').status, 'answered')
        self.assertIsNone(self.model.calls[-1].context)
