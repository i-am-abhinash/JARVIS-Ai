import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore, ModelRequest, ModelReply
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_memory import AdaptiveMemory, Memory
from jarvis.core.model_contract import ModelProfile, ModelSlot
from jarvis.core.model_readiness import ModelReadiness, Probe


CAPS=frozenset({'conversation','context','memory'})


class Backend:
    def __init__(self,version,text='expected'):
        self.version=version
        self.text=text
        self.last=None

    def respond(self,request):
        self.last=request
        return ModelReply(self.text,self.version)


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.slot=ModelSlot()
        self.old=Backend('old')
        self.slot.install(ModelProfile('old',CAPS,experimental=False),self.old)
        snapshot=ContextSession().analyze('Explain sorting')
        request=ModelRequest('Explain sorting',(),(Memory('sorting','array algorithms','fact','user'),),snapshot)
        self.probe=Probe('p',request,lambda r:r.text=='expected')
        self.gate=ModelReadiness(self.slot,(self.probe,))

    def profile(self,version='new',**kwargs):
        return ModelProfile(version,CAPS,**kwargs)

    def test_assessment_does_not_activate(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new'))
        self.assertTrue(result.eligible)
        self.assertEqual(self.slot.profile.version,'old')
        self.assertTrue(self.gate.activate(result,approved=True))
        self.assertEqual(self.slot.profile.version,'new')

    def test_wrong_answer_blocks_activation(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new','wrong'))
        self.assertEqual(result.results[0].status,'incorrect')
        self.assertFalse(self.gate.activate(result,approved=True))
        self.assertEqual(self.slot.profile.version,'old')

    def test_experimental_never_promoted(self):
        result=self.gate.assess(self.profile(),Backend('new'))
        self.assertEqual(result.results[0].status,'passed')
        self.assertFalse(result.eligible)
        self.assertFalse(self.gate.activate(result,approved=True))

    def test_insufficient_capabilities(self):
        result=self.gate.assess(ModelProfile('new',frozenset({'conversation'}),experimental=False),Backend('new'))
        self.assertFalse(result.eligible)

    def test_version_mismatch(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('wrong'))
        self.assertEqual(result.results[0].status,'error')
        self.assertFalse(result.eligible)

    def test_empty_reply(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new',' '))
        self.assertEqual(result.results[0].status,'error')

    def test_latency_gate(self):
        times=iter((0.0,2.0))
        gate=ModelReadiness(self.slot,(self.probe,),max_seconds=1,clock=lambda:next(times))
        result=gate.assess(self.profile(experimental=False),Backend('new'))
        self.assertEqual(result.results[0].status,'slow')
        self.assertFalse(result.eligible)

    def test_denial_consumes_report(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new'))
        self.assertFalse(self.gate.activate(result,approved=False))
        self.assertFalse(self.gate.activate(result,approved=True))

    def test_forged_report_rejected(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new'))
        self.assertFalse(self.gate.activate(replace(result,token='fake'),approved=True))
        self.assertEqual(self.slot.profile.version,'old')

    def test_stale_report_after_new_install(self):
        result=self.gate.assess(self.profile(experimental=False),Backend('new'))
        self.slot.install(self.profile('other',experimental=False),Backend('other'))
        self.assertFalse(self.gate.activate(result,approved=True))
        self.assertEqual(self.slot.profile.version,'other')

    def test_new_assessment_invalidates_old(self):
        a=self.gate.assess(self.profile(experimental=False),Backend('new'))
        b=self.gate.assess(self.profile('other',experimental=False),Backend('other'))
        self.assertFalse(self.gate.activate(a,approved=True))
        self.assertTrue(self.gate.activate(b,approved=True))

    def test_invalid_suite(self):
        for probes in ((),(self.probe,self.probe)):
            with self.assertRaises(ValueError):
                ModelReadiness(self.slot,probes)

    def test_context_and_memory_probe(self):
        session=ContextSession()
        snapshot=session.analyze('Explain sorting')
        request=ModelRequest('Explain sorting',(('verbosity','detailed'),),
                             (Memory('sorting','array algorithms','fact','user'),),snapshot)
        backend=Backend('new')
        gate=ModelReadiness(self.slot,(Probe('ctx',request,lambda r:backend.last==request),))
        self.assertTrue(gate.assess(self.profile(experimental=False),backend).eligible)

    def test_state_survives_guarded_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'db'
            store=ExperienceStore(path)
            mem=AdaptiveMemory(path)
            mem.remember('local','sorting','array algorithms',consent=True)
            store.set_preference('verbosity','detailed')
            core=AdaptiveCore(store,self.slot,context=ContextSession(),memory=mem,scope='local')
            turn=core.handle('Explain sorting')
            store.feedback(turn.id,True)
            backend=Backend('new')
            result=self.gate.assess(self.profile(experimental=False),backend)
            self.assertTrue(self.gate.activate(result,approved=True))
            self.assertEqual(core.handle('continue').model_version,'new')
            self.assertEqual(backend.last.context.topic,'sorting')
            self.assertEqual(backend.last.memories[0].value,'array algorithms')
            self.assertEqual(dict(backend.last.preferences)['verbosity'],'detailed')
            self.assertEqual(store.feedback_counts(),(1,0))

    def test_required_capabilities_must_be_exercised(self):
        gate=ModelReadiness(self.slot,(Probe('plain',ModelRequest('hello',()),lambda r:True),))
        report=gate.assess(self.profile(experimental=False),Backend('new'))
        self.assertEqual(report.results[0].status,'passed')
        self.assertFalse(report.eligible)

    def test_adapter_exception_blocks_activation(self):
        class Broken:
            def respond(self,request):
                raise RuntimeError('failure')
        report=self.gate.assess(self.profile(experimental=False),Broken())
        self.assertEqual(report.results[0].status,'error')
        self.assertFalse(self.gate.activate(report,approved=True))

    def test_incompatible_contract_leaves_active_unchanged(self):
        with self.assertRaises(ValueError):
            self.gate.assess(self.profile(contract_major=2,experimental=False),Backend('new'))
        self.assertEqual(self.slot.profile.version,'old')
