import json
import sys
import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_runtime import AdaptiveRuntime
from jarvis.core.adaptive_core import ModelReply, ModelRequest
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_memory import Memory
from jarvis.core.model_contract import ModelProfile
from jarvis.core.model_readiness import Probe
from jarvis.core.experimental_model import ExperimentalCodingModel


CAPS=frozenset({'conversation','context','memory'})


class Backend:
    def __init__(self,version):
        self.version=version
        self.last=None
    def respond(self,request):
        self.last=request
        return ModelReply('expected',self.version)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_model_absent_and_clarification(self):
        rt=AdaptiveRuntime(self.root)
        self.assertEqual(rt.ask('hello').status,'model_unavailable')
        self.assertEqual(rt.ask('continue').status,'clarification_required')
        self.assertEqual(rt.report().model_unavailable,1)
        self.assertEqual(rt.report().clarifications,1)

    def test_isolate_test_and_normal_storage(self):
        test=AdaptiveRuntime(self.root,test_only=True)
        normal=AdaptiveRuntime(self.root)
        test.remember('sorting','test value',consent=True)
        normal.remember('sorting','normal value',consent=True)
        self.assertEqual(test.recall('sorting')[0].value,'test value')
        self.assertEqual(normal.recall('sorting')[0].value,'normal value')
        self.assertNotEqual(test.root,normal.root)

    def test_experimental_requires_test_mode(self):
        rt=AdaptiveRuntime(self.root)
        with self.assertRaises(PermissionError):
            rt.install_test_model(ModelProfile('test',CAPS),Backend('test'))
        self.assertEqual(rt.ask('hello').status,'model_unavailable')

    def test_test_mode_rejects_production_activation(self):
        rt=AdaptiveRuntime(self.root,test_only=True)
        with self.assertRaises(PermissionError):
            rt.install_test_model(ModelProfile('prod',CAPS,experimental=False),Backend('prod'))
        with self.assertRaises(PermissionError):
            rt.configure_readiness(())

    def test_complete_interaction_and_feedback(self):
        rt=AdaptiveRuntime(self.root,test_only=True)
        backend=Backend('test')
        rt.install_test_model(ModelProfile('test',CAPS),backend)
        rt.remember('sorting','array algorithms',consent=True)
        rt.set_preference('verbosity','detailed')
        first=rt.ask('Explain sorting')
        rt.feedback(first.id,accepted=True)
        second=rt.ask('continue')
        self.assertEqual(second.status,'answered')
        self.assertEqual(backend.last.context.topic,'sorting')
        self.assertEqual(backend.last.memories[0].value,'array algorithms')
        self.assertEqual(dict(backend.last.preferences)['verbosity'],'detailed')
        self.assertEqual(rt.report().feedback_acceptance.rate,1)
        self.assertEqual(rt.report().response_availability.total,2)

    def test_learning_reset_and_reopen(self):
        rt=AdaptiveRuntime(self.root,test_only=True)
        for i in range(5):
            rt.observe_style(str(i),'tone','casual',accepted=True,confirmed=True)
        self.assertTrue(rt.apply_style(rt.propose_style('tone'),approved=True))
        reopened=AdaptiveRuntime(self.root,test_only=True)
        backend=Backend('test')
        reopened.install_test_model(ModelProfile('test',CAPS),backend)
        reopened.ask('hello')
        self.assertEqual(dict(backend.last.preferences)['tone'],'casual')
        reopened.learning.reset('local',forget_evidence=True)
        reopened.ask('hello')
        self.assertNotIn('tone',dict(backend.last.preferences))

    def test_clear_session_not_persistent_memory(self):
        rt=AdaptiveRuntime(self.root,test_only=True)
        rt.install_test_model(ModelProfile('test',CAPS),Backend('test'))
        rt.remember('sorting','array',consent=True)
        rt.ask('Explain sorting')
        rt.clear_session()
        self.assertEqual(rt.ask('continue').status,'clarification_required')
        self.assertEqual(rt.recall('sorting')[0].value,'array')
        self.assertEqual(rt.forget('sorting'),1)

    def test_approved_text_stats_without_model(self):
        rt=AdaptiveRuntime(self.root)
        review=rt.prepare_task('text_stats',(('text','one two'),))
        result=rt.execute(review,approved=True)
        self.assertEqual(result.status,'verified')
        self.assertEqual(json.loads(result.steps[0].output)['words'],2)
        self.assertEqual(rt.report().execution_verification.rate,1)
        self.assertEqual(rt.execute(review,approved=True).status,'invalid_review')

    def test_note_opt_in_and_denial(self):
        rt=AdaptiveRuntime(self.root)
        args=(('name','note.txt'),('text','hello'))
        with self.assertRaises(ValueError):
            rt.prepare_task('create_note',args)
        rt=AdaptiveRuntime(self.root,allow_notes=True)
        review=rt.prepare_task('create_note',args)
        self.assertEqual(rt.execute(review,approved=False).status,'denied')
        self.assertFalse((rt.workspace/'note.txt').exists())
        self.assertEqual(rt.execute(rt.prepare_task('create_note',args),approved=True).status,'verified')
        self.assertEqual((rt.workspace/'note.txt').read_text(),'hello')

    def test_guarded_normal_activation_and_swap(self):
        rt=AdaptiveRuntime(self.root)
        snapshot=ContextSession().analyze('Explain sorting')
        req=ModelRequest('Explain sorting',(),(Memory('sorting','array','fact','user'),),snapshot)
        rt.configure_readiness((Probe('p',req,lambda reply:reply.text=='expected'),))
        for version in ('first','second'):
            backend=Backend(version)
            report=rt.assess_model(ModelProfile(version,CAPS,experimental=False),backend)
            self.assertTrue(rt.activate_model(report,approved=True))
            self.assertEqual(rt.ask('Explain sorting').model_version,version)
            rt.remember('sorting','array',consent=True)
        self.assertEqual(backend.last.memories[0].value,'array')
        self.assertEqual(rt.report().response_availability.total,2)

    def test_failed_candidate_keeps_no_model(self):
        rt=AdaptiveRuntime(self.root)
        rt.configure_readiness((Probe('p',ModelRequest('hi',()),lambda reply:False),))
        report=rt.assess_model(ModelProfile('candidate',CAPS,experimental=False),Backend('candidate'))
        self.assertFalse(rt.activate_model(report,approved=True))
        self.assertEqual(rt.ask('hi').status,'model_unavailable')

    def test_experimental_subprocess_lifecycle(self):
        script=self.root/'fixture.py'
        script.write_text("""import json,sys
lang=sys.argv[sys.argv.index('--language')+1]
print(json.dumps({'status':'unverified','language':lang,
'general_correctness_established':False,'code':'raise RuntimeError()'}))
""",encoding='utf-8')
        rt=AdaptiveRuntime(self.root,test_only=True)
        rt.install_test_model(ModelProfile('fixture',frozenset({'structured_coding'})),
                              ExperimentalCodingModel(sys.executable,script,'fixture'))
        text=json.dumps({'name':'gcd','args':['a','b'],'instruction':'gcd','language':'python'})
        turn=rt.ask(text)
        self.assertEqual(turn.status,'answered')
        self.assertIn('TEST ONLY',turn.text)
        rt.feedback(turn.id,accepted=True)
        self.assertEqual(rt.report().feedback_acceptance.rate,1)
        self.assertEqual(rt.ask('hello').status,'model_error')

    def test_restart_preserves_state_not_model(self):
        rt=AdaptiveRuntime(self.root,test_only=True)
        rt.install_test_model(ModelProfile('test',CAPS),Backend('test'))
        rt.remember('sorting','array',consent=True)
        rt.feedback(rt.ask('Explain sorting').id,accepted=True)
        restarted=AdaptiveRuntime(self.root,test_only=True)
        self.assertEqual(restarted.recall('sorting')[0].value,'array')
        self.assertEqual(restarted.report().feedback_acceptance.rate,1)
        self.assertEqual(restarted.ask('hello').status,'model_unavailable')
