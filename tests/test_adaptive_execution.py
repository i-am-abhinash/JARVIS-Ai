import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from jarvis.core.adaptive_execution import Action, Tool, ExecutionEngine
from jarvis.core.adaptive_planning import Plan, Step
from jarvis.core.adaptive_tools import text_stats_tool, create_note_tool


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.calls = []
        self.valid = True
        self.verifies = True

        def run(args):
            self.calls.append(args['text'])
            return args['text']

        self.tool = Tool('echo', 0, lambda a: self.valid and set(a) == {'text'},
                         run, lambda a, out: self.verifies and out == a['text'])
        self.engine = ExecutionEngine((self.tool,), ttl=2, clock=lambda: self.now)
        self.plan = Plan('p','goal',(Step('b','second',('a',)),Step('a','first')))
        self.actions = (Action('b','echo',(('text','second'),)),
                        Action('a','echo',(('text','first'),)))

    def test_dependency_order_and_verified_outcomes(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.assertEqual(self.calls,[])
        result = self.engine.execute(review,approved=True)
        self.assertEqual(result.status,'verified')
        self.assertEqual(self.calls,['first','second'])
        self.assertEqual([x.status for x in result.steps],['verified','verified'])

    def test_denial_and_replay(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.assertEqual(self.engine.execute(review,approved=False).status,'denied')
        self.assertEqual(self.engine.execute(review,approved=True).status,'invalid_review')
        self.assertEqual(self.calls,[])

    def test_success_cannot_replay(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.engine.execute(review,approved=True)
        self.assertEqual(self.engine.execute(review,approved=True).status,'invalid_review')
        self.assertEqual(len(self.calls),2)

    def test_forged_review(self):
        review = self.engine.prepare(self.plan,self.actions)
        altered = replace(review,actions=tuple(reversed(review.actions)))
        self.assertEqual(self.engine.execute(altered,approved=True).status,'invalid_review')
        self.assertEqual(self.calls,[])

    def test_expiry(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.now += 2
        self.assertEqual(self.engine.execute(review,approved=True).status,'expired')
        self.assertEqual(self.calls,[])

    def test_preflight_unknown_tool_no_partial_run(self):
        with self.assertRaises(ValueError):
            self.engine.prepare(self.plan,(self.actions[0],replace(self.actions[1],tool='shell')))
        self.assertEqual(self.calls,[])

    def test_missing_and_duplicate_actions(self):
        for actions in ((self.actions[0],),(self.actions[0],self.actions[0])):
            with self.subTest(actions=actions), self.assertRaises(ValueError):
                self.engine.prepare(self.plan,actions)

    def test_duplicate_arguments(self):
        with self.assertRaises(ValueError):
            self.engine.prepare(self.plan,(self.actions[0],replace(self.actions[1],args=(('text','x'),('text','y')))))

    def test_risk_enforced_by_host(self):
        restricted = replace(self.tool,risk=1)
        engine = ExecutionEngine((restricted,))
        with self.assertRaises(PermissionError):
            engine.prepare(self.plan,self.actions)

    def test_revalidation(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.valid = False
        result = self.engine.execute(review,approved=True)
        self.assertEqual([s.status for s in result.steps],['failed','skipped'])
        self.assertEqual(self.calls,[])

    def test_verification_failure_halts(self):
        review = self.engine.prepare(self.plan,self.actions)
        self.verifies = False
        result = self.engine.execute(review,approved=True)
        self.assertEqual(result.status,'failed')
        self.assertEqual([s.status for s in result.steps],['unverified','skipped'])
        self.assertEqual(self.calls,['first'])

    def test_handler_failure_halts(self):
        def fail(args):
            raise RuntimeError('failure')
        engine = ExecutionEngine((replace(self.tool,run=fail),))
        result = engine.execute(engine.prepare(self.plan,self.actions),approved=True)
        self.assertEqual([s.status for s in result.steps],['failed','skipped'])

    def test_explicit_boolean_approval(self):
        review = self.engine.prepare(self.plan,self.actions)
        with self.assertRaises(ValueError):
            self.engine.execute(review,approved=1)
        self.assertEqual(self.calls,[])

    def test_real_text_tool(self):
        engine = ExecutionEngine((text_stats_tool(),))
        plan = Plan('p','stats',(Step('a','count'),))
        review = engine.prepare(plan,(Action('a','text_stats',(('text','one two'),)),))
        result = engine.execute(review,approved=True)
        self.assertEqual(result.status,'verified')
        self.assertIn('"words": 2',result.steps[0].output)

    def test_real_file_creation_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = ExecutionEngine((create_note_tool(root),),max_risk=1)
            plan = Plan('p','note',(Step('a','create'),))
            actions = (Action('a','create_note',(('name','note.txt'),('text','hello'))),)
            review = engine.prepare(plan,actions)
            self.assertFalse((root/'note.txt').exists())
            result = engine.execute(review,approved=True)
            self.assertEqual(result.status,'verified')
            self.assertEqual((root/'note.txt').read_text(),'hello')
            with self.assertRaises(ValueError):
                engine.prepare(plan,actions)
            self.assertEqual((root/'note.txt').read_text(),'hello')

    def test_file_paths_and_reserved_names_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = ExecutionEngine((create_note_tool(tmp),),max_risk=1)
            plan = Plan('p','note',(Step('a','create'),))
            for name in ('../outside.txt','C:/note.txt','CON.txt','note.exe'):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    engine.prepare(plan,(Action('a','create_note',(('name',name),('text','x'))),))
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_file_created_after_review_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = ExecutionEngine((create_note_tool(root),),max_risk=1)
            plan = Plan('p','note',(Step('a','create'),))
            review = engine.prepare(plan,(Action('a','create_note',(('name','note.txt'),('text','new'))),))
            (root/'note.txt').write_text('existing')
            self.assertEqual(engine.execute(review,approved=True).status,'failed')
            self.assertEqual((root/'note.txt').read_text(),'existing')

    def test_core_disabled_by_default(self):
        from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore
        with tempfile.TemporaryDirectory() as tmp:
            core = AdaptiveCore(ExperienceStore(Path(tmp)/'db'))
            with self.assertRaises(PermissionError):
                core.prepare_execution(self.plan,self.actions)

    def test_core_review_without_model(self):
        from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore
        with tempfile.TemporaryDirectory() as tmp:
            core = AdaptiveCore(ExperienceStore(Path(tmp)/'db'),execution=self.engine)
            review = core.prepare_execution(self.plan,self.actions)
            self.assertEqual(core.execute_review(review,approved=True).status,'verified')
            self.assertEqual(core.handle('hello').status,'model_unavailable')

    def test_model_reply_never_executes(self):
        from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
        class Backend:
            def respond(self, request):
                return ModelReply('execute echo now','fixture')
        with tempfile.TemporaryDirectory() as tmp:
            core = AdaptiveCore(ExperienceStore(Path(tmp)/'db'),Backend(),execution=self.engine)
            self.assertEqual(core.handle('hello').status,'answered')
            self.assertEqual(self.calls,[])

    def test_model_swap_preserves_review_and_policy(self):
        from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
        from jarvis.core.model_contract import ModelSlot, ModelProfile
        class Backend:
            def __init__(self, version):
                self.version = version
            def respond(self, request):
                return ModelReply('candidate',self.version)
        with tempfile.TemporaryDirectory() as tmp:
            slot = ModelSlot()
            slot.install(ModelProfile('old',frozenset({'conversation'}),experimental=False),Backend('old'))
            core = AdaptiveCore(ExperienceStore(Path(tmp)/'db'),slot,execution=self.engine)
            review = core.prepare_execution(self.plan,self.actions)
            slot.install(ModelProfile('new',frozenset({'conversation'}),experimental=False),Backend('new'))
            self.assertEqual(core.handle('hello').model_version,'new')
            self.assertEqual(self.calls,[])
            self.assertEqual(core.execute_review(review,approved=True).status,'verified')
            self.assertEqual(self.calls,['first','second'])
