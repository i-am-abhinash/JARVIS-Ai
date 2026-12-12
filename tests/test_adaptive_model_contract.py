import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_memory import AdaptiveMemory
from jarvis.core.model_contract import ModelSlot, ModelProfile


class Backend:
    def __init__(self, version):
        self.version = version
        self.last = None

    def respond(self, request):
        self.last = request
        return ModelReply('candidate ' + self.version, self.version)


class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'adaptive.db'
        self.store = ExperienceStore(path)
        self.memory = AdaptiveMemory(path)
        self.slot = ModelSlot(allow_experimental=True)
        self.core = AdaptiveCore(self.store, self.slot, memory=self.memory,
                                 scope='local', context=ContextSession())

    def profile(self, version, caps=('conversation', 'context', 'memory'), **kwargs):
        return ModelProfile(version, frozenset(caps), **kwargs)

    def test_swap_preserves_state(self):
        old, new = Backend('old'), Backend('new')
        self.slot.install(self.profile('old'), old)
        self.store.set_preference('verbosity', 'detailed')
        self.memory.remember('local', 'sorting', 'array sorting', consent=True)
        turn = self.core.handle('Explain sorting')
        self.store.feedback(turn.id, True)
        self.slot.install(self.profile('new', experimental=False), new)
        turn2 = self.core.handle('continue')
        self.assertEqual(turn2.model_version, 'new')
        self.assertEqual(new.last.context.topic, 'sorting')
        self.assertEqual(new.last.memories[0].value, 'array sorting')
        self.assertEqual(dict(new.last.preferences)['verbosity'], 'detailed')
        self.assertEqual(self.store.feedback_counts(), (1,0))
        self.slot.install(self.profile('old'), old)
        self.assertEqual(self.core.handle('continue').model_version, 'old')

    def test_failed_install_preserves_backend(self):
        old = Backend('old')
        self.slot.install(self.profile('old'), old)
        with self.assertRaises(ValueError):
            self.slot.install(self.profile('new', contract_major=2), Backend('new'))
        self.assertEqual(self.core.handle('Explain sorting').model_version,'old')

    def test_experimental_disabled_by_default(self):
        with self.assertRaises(PermissionError):
            ModelSlot().install(self.profile('old'), Backend('old'))

    def test_capability_filter(self):
        backend = Backend('coding')
        self.slot.install(self.profile('coding', ('structured_coding',)), backend)
        self.assertEqual(self.core.handle('Explain sorting').status,'model_error')
        self.assertIsNone(backend.last)
        self.memory.remember('local','gcd','gcd fact',consent=True)
        turn = self.core.handle('{"name":"gcd","args":["a","b"],"instruction":"gcd","language":"python"}')
        self.assertEqual(turn.status,'answered')
        self.assertEqual(backend.last.memories,())
        self.assertIsNone(backend.last.context)

    def test_version_mismatch(self):
        self.slot.install(self.profile('old'), Backend('wrong'))
        self.assertEqual(self.core.handle('Explain sorting').status,'model_error')

    def test_empty_slot(self):
        self.assertEqual(self.core.handle('Explain sorting').status,'model_error')

    def test_bad_backend(self):
        with self.assertRaises(TypeError):
            self.slot.install(self.profile('old'), object())

    def test_unknown_capability(self):
        with self.assertRaises(ValueError):
            self.slot.install(self.profile('old', ('unknown',)), Backend('old'))
