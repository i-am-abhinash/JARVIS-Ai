import json
import sys
import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore
from jarvis.core.experimental_model import ExperimentalCodingModel


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / 'model.py'
        self.store = ExperienceStore(self.root / 'test.db')
        self.request = json.dumps({'name':'gcd','args':['a','b'],
                                   'instruction':'find gcd','language':'python'})

    def core(self, body, timeout=10):
        self.script.write_text(body, encoding='utf-8')
        adapter = ExperimentalCodingModel(sys.executable, self.script, 'fixture', timeout)
        return AdaptiveCore(self.store, adapter, context=ContextSession())

    def test_subprocess_contract(self):
        core = self.core("""import argparse, json
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--request')
p.add_argument('--language')
a = p.parse_args()
r = json.loads(Path(a.request).read_text(encoding='utf-8'))
assert set(r) == {'name', 'args', 'instruction'}
assert r['name'] == 'gcd'
print(json.dumps({'status':'unverified','language':a.language,
                  'general_correctness_established':False,'code':'raise RuntimeError()'}))
""")
        turn = core.handle(self.request)
        self.assertEqual(turn.status, 'answered')
        self.assertIn('TEST ONLY', turn.text)
        self.assertIn('raise RuntimeError()', turn.text)

    def test_malformed_response(self):
        self.assertEqual(self.core("print('not json')").handle(self.request).status,
                         'model_error')

    def test_nonzero_exit(self):
        self.assertEqual(self.core("raise SystemExit(2)").handle(self.request).status,
                         'model_error')

    def test_timeout(self):
        self.assertEqual(self.core('import time; time.sleep(5)', timeout=0.1)
                         .handle(self.request).status, 'model_error')

    def test_disallowed_execution_cases(self):
        core = self.core("raise RuntimeError('must not run')")
        request = json.loads(self.request)
        request['cases'] = []
        self.assertEqual(core.handle(json.dumps(request)).status, 'clarification_required')
