import tempfile
import unittest
from pathlib import Path
from dataclasses import replace
from jarvis.core.adaptive_learning import AdaptiveLearning
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
from jarvis.core.model_contract import ModelSlot, ModelProfile


class Backend:
    def __init__(self, version):
        self.version = version
        self.last = None

    def respond(self, request):
        self.last = request
        return ModelReply('candidate', self.version)


class LearningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'test.db'
        self.learning = AdaptiveLearning(self.path)

    def evidence(self, n=5, scope='local', value='detailed'):
        for i in range(n):
            self.learning.observe(scope,str(i),'verbosity',value,accepted=True,confirmed=True)

    def test_consent_required(self):
        with self.assertRaises(PermissionError):
            self.learning.observe('local','1','verbosity','detailed',accepted=True)

    def test_duplicate_evidence_not_counted(self):
        for _ in range(5):
            self.learning.observe('local','same','verbosity','detailed',accepted=True,confirmed=True)
        self.assertIsNone(self.learning.propose('local','verbosity'))

    def test_insufficient_evidence(self):
        self.evidence(4)
        self.assertIsNone(self.learning.propose('local','verbosity'))

    def test_conflicting_feedback(self):
        self.evidence()
        for i in range(5,8):
            self.learning.observe('local',str(i),'verbosity','concise',accepted=True,confirmed=True)
        self.assertIsNone(self.learning.propose('local','verbosity'))

    def test_threshold_and_approval(self):
        self.evidence()
        self.learning.observe('local','5','verbosity','detailed',accepted=False,confirmed=True)
        p=self.learning.propose('local','verbosity')
        self.assertEqual((p.support,p.total),(5,6))
        self.assertEqual(self.learning.preferences('local'),())
        self.assertTrue(self.learning.apply(p,approved=True))
        self.assertEqual(self.learning.preferences('local'),(('verbosity','detailed'),))

    def test_denial_and_replay(self):
        self.evidence()
        p=self.learning.propose('local','verbosity')
        self.assertFalse(self.learning.apply(p,approved=False))
        self.assertFalse(self.learning.apply(p,approved=True))
        self.assertEqual(self.learning.preferences('local'),())

    def test_forged_proposal(self):
        self.evidence()
        p=self.learning.propose('local','verbosity')
        self.assertFalse(self.learning.apply(replace(p,value='concise'),approved=True))
        self.assertEqual(self.learning.preferences('local'),())

    def test_stale_proposal(self):
        self.evidence()
        p=self.learning.propose('local','verbosity')
        self.learning.observe('local','new','verbosity','concise',accepted=True,confirmed=True)
        self.assertFalse(self.learning.apply(p,approved=True))

    def test_reopen_and_scope(self):
        self.evidence()
        self.learning.apply(self.learning.propose('local','verbosity'),approved=True)
        reopened=AdaptiveLearning(self.path)
        self.assertEqual(reopened.preferences('local'),(('verbosity','detailed'),))
        self.assertEqual(reopened.preferences('other'),())
        self.assertIsNone(reopened.propose('other','verbosity'))

    def test_reset_and_forget(self):
        self.evidence()
        self.learning.apply(self.learning.propose('local','verbosity'),approved=True)
        self.learning.reset('local',forget_evidence=True)
        self.assertEqual(self.learning.preferences('local'),())
        self.assertIsNone(self.learning.propose('local','verbosity'))

    def test_reset_invalidates_pending(self):
        self.evidence()
        p=self.learning.propose('local','verbosity')
        self.learning.reset('local')
        self.assertFalse(self.learning.apply(p,approved=True))

    def test_permission_learning_rejected(self):
        with self.assertRaises(ValueError):
            self.learning.observe('local','1','permission','admin',accepted=True,confirmed=True)

    def test_invalid_boolean(self):
        with self.assertRaises(ValueError):
            self.learning.observe('local','1','verbosity','detailed',accepted=1,confirmed=True)

    def test_integration_explicit_preference_priority_and_swap(self):
        self.evidence()
        self.learning.apply(self.learning.propose('local','verbosity'),approved=True)
        store=ExperienceStore(self.path)
        slot=ModelSlot()
        a,b=Backend('a'),Backend('b')
        for backend in (a,b):
            slot.install(ModelProfile(backend.version,frozenset({'conversation'}),experimental=False),backend)
            core=AdaptiveCore(store,slot,learning=self.learning,scope='local')
            self.assertEqual(core.handle('hello').status,'answered')
            self.assertEqual(dict(backend.last.preferences)['verbosity'],'detailed')
        store.set_preference('verbosity','concise')
        core.handle('hello')
        self.assertEqual(dict(b.last.preferences)['verbosity'],'concise')

    def test_no_implicit_learning_from_model(self):
        backend=Backend('fixture')
        core=AdaptiveCore(ExperienceStore(self.path),backend,learning=self.learning,scope='local')
        for _ in range(6):
            core.handle('prefer detailed')
        self.assertIsNone(self.learning.propose('local','verbosity'))
