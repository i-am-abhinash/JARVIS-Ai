import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
from jarvis.core.adaptive_memory import AdaptiveMemory


class RecordingModel:
    def respond(self, request):
        self.request = request
        return ModelReply('candidate', 'test')


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'adaptive.db'
        self.store = ExperienceStore(path)
        self.memory = AdaptiveMemory(path)
        self.model = RecordingModel()

    def test_recall_in_model_request(self):
        self.memory.remember('local','python','use Python',consent=True)
        self.memory.remember('other','python','private',consent=True)
        core = AdaptiveCore(self.store,self.model,memory=self.memory,scope='local')
        turn = core.handle('python question')
        self.assertEqual(turn.status,'answered')
        self.assertEqual([m.value for m in self.model.request.memories],['use Python'])
        self.store.feedback(turn.id,True)
        self.assertEqual(self.store.feedback_counts(),(1,0))
        self.memory.forget('local')
        core.handle('python question')
        self.assertEqual(self.model.request.memories,())

    def test_opt_in_scope(self):
        with self.assertRaises(ValueError):
            AdaptiveCore(self.store,self.model,memory=self.memory)
        self.assertEqual(AdaptiveCore(self.store,self.model).handle('python').status,'answered')
        self.assertEqual(self.model.request.memories,())

    def test_no_implicit_memory_write(self):
        core = AdaptiveCore(self.store,self.model,memory=self.memory,scope='local')
        core.handle('remember Python secretly')
        self.assertEqual(self.memory.recall('local','Python'),())
