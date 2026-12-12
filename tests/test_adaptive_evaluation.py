import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_evaluation import AdaptiveEvaluation, compare_verified_cases
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelReply
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_execution import Action, ExecutionEngine
from jarvis.core.adaptive_tools import text_stats_tool
from jarvis.core.adaptive_planning import Plan, Step
from jarvis.core.model_contract import ModelSlot, ModelProfile


class Backend:
    def __init__(self,version):
        self.version=version
    def respond(self,request):
        return ModelReply('unverified candidate',self.version)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'db'
        self.ev=AdaptiveEvaluation(self.path)
        self.store=ExperienceStore(self.path)

    def test_empty_report_not_perfect_accuracy(self):
        report=self.ev.report('local')
        self.assertIsNone(report.feedback_acceptance.rate)
        self.assertIsNone(report.response_availability.rate)
        self.assertIsNone(report.execution_verification.rate)

    def test_separate_denominators(self):
        for i,status in enumerate(('answered','answered','model_error','model_unavailable','clarification_required')):
            self.ev.record('local',str(i),'response',status,'v' if status=='answered' else None)
        self.ev.feedback('local','0',accepted=True)
        for i,status in enumerate(('verified','failed','denied','expired','invalid_review')):
            self.ev.record('local',str(i),'execution',status)
        report=self.ev.report('local')
        self.assertEqual(report.response_availability.rate,.5)
        self.assertEqual(report.feedback_acceptance.total,1)
        self.assertEqual(report.execution_verification.rate,.5)
        self.assertEqual(report.clarifications,1)

    def test_duplicate_event_and_feedback_revision(self):
        self.assertTrue(self.ev.record('local','a','response','answered','v'))
        self.assertFalse(self.ev.record('local','a','response','answered','v'))
        self.ev.feedback('local','a',accepted=True)
        self.ev.feedback('local','a',accepted=False)
        self.assertEqual(self.ev.report('local').feedback_acceptance.rate,0)
        self.assertEqual(self.ev.report('local').feedback_acceptance.total,1)

    def test_scope_persistence_and_forget(self):
        self.ev.record('local','a','response','answered','v')
        self.ev.record('other','a','response','answered','v')
        reopened=AdaptiveEvaluation(self.path)
        self.assertEqual(reopened.report('local').response_availability.total,1)
        self.assertEqual(reopened.forget('local'),1)
        self.assertEqual(reopened.report('local').response_availability.total,0)
        self.assertEqual(reopened.report('other').response_availability.total,1)

    def test_feedback_requires_answered_event(self):
        self.ev.record('local','a','response','model_error')
        for scope in ('local','other'):
            with self.assertRaises(ValueError):
                self.ev.feedback(scope,'a',accepted=True)

    def test_window_and_version(self):
        for i in range(3):
            self.ev.record('local',str(i),'response','answered','a' if i<2 else 'b')
        self.assertEqual(self.ev.report('local',limit=1).response_availability.total,1)
        self.ev.feedback('local','0',accepted=True)
        self.ev.feedback('local','2',accepted=False)
        self.assertIsNone(self.ev.report('local',version='a').response_availability.rate)
        self.assertEqual(self.ev.report('local',version='a').feedback_acceptance.rate,1)

    def test_recurring_errors_recommendation(self):
        for i in range(3):
            self.ev.record('local',str(i),'response','model_error')
        self.assertTrue(self.ev.report('local').recommendations)

    def test_low_feedback_recommendation(self):
        for i in range(5):
            self.ev.record('local',str(i),'response','answered','v')
            self.ev.feedback('local',str(i),accepted=False)
        self.assertIn('Review response preferences',self.ev.report('local').recommendations[0])

    def test_invalid_events(self):
        for kind,status,version in [('x','answered','v'),('response','answered',None),('execution','verified','v')]:
            with self.subTest(kind=kind,status=status), self.assertRaises(ValueError):
                self.ev.record('local','a',kind,status,version)

    def test_paired_benchmark_comparison(self):
        result=compare_verified_cases({'a':True,'b':False,'c':False},{'a':False,'b':True,'c':True})
        self.assertEqual((result.improved,result.regressed),(2,1))
        self.assertAlmostEqual(result.delta,1/3)

    def test_benchmark_requires_same_cases_and_booleans(self):
        for a,b in [({},{}),({'a':True},{'b':True}),({'a':1},{'a':True})]:
            with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                compare_verified_cases(a,b)

    def test_core_records_and_replaces_model(self):
        slot=ModelSlot()
        core=AdaptiveCore(self.store,slot,context=ContextSession(),evaluation=self.ev,scope='local')
        for version in ('old','new'):
            slot.install(ModelProfile(version,frozenset({'conversation'}),experimental=False),Backend(version))
            turn=core.handle('Explain sorting')
            core.record_feedback(turn.id,version=='new')
        self.assertEqual(core.evaluate_performance().response_availability.total,2)
        self.assertEqual(core.evaluate_performance().feedback_acceptance.rate,.5)
        self.assertEqual(self.ev.report('local',version='new').feedback_acceptance.rate,1)
        self.assertEqual(self.store.feedback_counts(),(1,1))

    def test_core_records_execution_denial_and_success(self):
        engine=ExecutionEngine((text_stats_tool(),))
        core=AdaptiveCore(self.store,execution=engine,evaluation=self.ev,scope='local')
        plan=Plan('p','stats',(Step('a','count'),))
        actions=(Action('a','text_stats',(('text','one two'),)),)
        for approved in (False,True):
            core.execute_review(core.prepare_execution(plan,actions),approved=approved)
        self.assertEqual(core.evaluate_performance().execution_verification.total,1)
        self.assertEqual(core.evaluate_performance().execution_verification.rate,1)

    def test_telemetry_failure_does_not_change_answer(self):
        core=AdaptiveCore(self.store,Backend('v'),evaluation=self.ev,scope='local')
        def broken(*args):
            raise OSError('disk unavailable')
        self.ev.record=broken
        self.assertEqual(core.handle('hello').status,'answered')
        self.assertEqual(core.evaluation_errors,1)

    def test_disabled_by_default(self):
        core=AdaptiveCore(self.store,Backend('v'))
        self.assertEqual(core.handle('hello').status,'answered')
        with self.assertRaises(ValueError):
            core.evaluate_performance()

    def test_low_execution_verification_recommendation(self):
        for i in range(3):
            self.ev.record('local',str(i),'execution','failed')
        self.assertIn('Inspect tool preconditions',self.ev.report('local').recommendations[0])

    def test_core_telemetry_failure_does_not_repeat_side_effect(self):
        calls=[]
        from jarvis.core.adaptive_execution import Tool
        tool=Tool('count',0,lambda a: True,lambda a: calls.append(1) or 'ok',lambda a,o: o=='ok')
        core=AdaptiveCore(self.store,execution=ExecutionEngine((tool,)),evaluation=self.ev,scope='local')
        plan=Plan('p','count',(Step('a','count'),))
        review=core.prepare_execution(plan,(Action('a','count'),))
        def broken(*args):
            raise OSError('disk unavailable')
        self.ev.record=broken
        self.assertEqual(core.execute_review(review,approved=True).status,'verified')
        self.assertEqual(calls,[1])
        self.assertEqual(core.evaluation_errors,1)
