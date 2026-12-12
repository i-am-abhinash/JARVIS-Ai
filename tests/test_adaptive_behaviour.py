from datetime import datetime,timedelta
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
import sqlite3
from jarvis.core.adaptive_runtime import AdaptiveRuntime
from jarvis.core.adaptive_behaviour import emotion_cue,style_cue,BehaviourContext
from jarvis.core.adaptive_core import ModelRequest,ModelReply
from jarvis.core.adaptive_context import ContextSession
from jarvis.core.adaptive_memory import Memory
from jarvis.core.model_contract import ModelProfile
from jarvis.core.model_readiness import Probe


CAPS=frozenset({'conversation','context','memory','behaviour'})


class Backend:
    def __init__(self,version):
        self.version=version
        self.last=None
    def respond(self,request):
        self.last=request
        return ModelReply('candidate',self.version)


class BehaviourTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.rt=AdaptiveRuntime(self.root,test_only=True)
        self.now=datetime(2026,12,1,9)
        self.rt.behaviour.clock=lambda:self.now
        self.model=Backend('fixture')
        self.rt.install_test_model(ModelProfile('fixture',CAPS),self.model)

    def enable(self):
        self.rt.configure_behaviour(True,consent=True)

    def test_disabled_by_default(self):
        self.rt.ask('keep it short')
        self.rt.ask('Explain Python')
        self.assertIsNone(self.model.last.behaviour)
        self.assertIsNone(self.rt.behaviour_profile())
        with closing(sqlite3.connect(self.rt.root/'adaptive.db')) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM behaviour_activity').fetchone()[0],0)

    def test_consent(self):
        with self.assertRaises(PermissionError):
            self.rt.configure_behaviour(True)

    def test_recent_history_and_followup(self):
        self.enable()
        self.rt.remember('sorting','array algorithms',consent=True)
        self.rt.ask('Explain sorting')
        self.rt.ask('give me an example')
        self.assertEqual(self.model.last.context.topic,'sorting')
        self.assertEqual(self.model.last.memories[0].value,'array algorithms')
        self.assertEqual(self.model.last.behaviour.history[0].user,'Explain sorting')

    def test_history_bounded_and_reset(self):
        self.enable()
        for _ in range(9):
            self.rt.ask('hello')
        self.assertEqual(len(self.rt.behaviour_profile().history),6)
        self.rt.clear_session()
        self.assertEqual(self.rt.behaviour_profile().history,())

    def test_history_not_persisted(self):
        self.enable()
        self.rt.ask('private exchange')
        reopened=AdaptiveRuntime(self.root,test_only=True)
        self.assertTrue(reopened.behaviour.enabled)
        self.assertEqual(reopened.behaviour_profile().history,())
        with closing(sqlite3.connect(self.rt.root/'adaptive.db')) as db:
            self.assertNotIn('private exchange',' '.join(db.iterdump()))

    def test_explicit_style_cues_learn(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('keep it short')
        self.rt.ask('Explain sorting')
        self.assertEqual(dict(self.model.last.preferences)['verbosity'],'concise')

    def test_changing_preference(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('keep it short')
        self.now+=timedelta(days=21)
        for _ in range(3):
            self.rt.ask('explain in detail')
        self.rt.ask('hello')
        self.assertEqual(dict(self.model.last.preferences)['verbosity'],'detailed')

    def test_style_correction_linked_to_actual_turn(self):
        self.enable()
        with self.assertRaises(ValueError):
            self.rt.correct_style('fake','tone','casual',confirmed=True)
        for _ in range(3):
            turn=self.rt.ask('hello')
            self.rt.correct_style(turn.id,'tone','casual',confirmed=True)
        self.rt.ask('hello')
        self.assertEqual(dict(self.model.last.preferences)['tone'],'casual')

    def test_generic_feedback_not_style_evidence(self):
        self.enable()
        for _ in range(3):
            turn=self.rt.ask('hello')
            self.rt.feedback(turn.id,accepted=True)
        self.assertEqual(self.rt.behaviour.styles(),())

    def test_duplicate_style_correction_not_multiple_votes(self):
        self.enable()
        turn=self.rt.ask('hello')
        for _ in range(4):
            self.rt.correct_style(turn.id,'tone','casual',confirmed=True)
        self.assertEqual(self.rt.behaviour.styles(),())

    def test_emotional_self_report(self):
        self.enable()
        self.rt.ask("I'm frustrated")
        self.assertEqual(self.model.last.behaviour.emotion_cue,'frustrated')
        self.assertIn('without diagnosis',self.model.last.behaviour.response_hint)
        self.rt.ask('hello')
        self.assertIsNone(self.model.last.behaviour.emotion_cue)

    def test_ambiguous_emotional_language(self):
        for text in ("I'm not sad","she is sad","he said I am tired","write a story about sadness"):
            self.assertIsNone(emotion_cue(text))

    def test_situation_and_explicit_priority(self):
        self.enable()
        self.rt.set_preference('verbosity','detailed')
        self.rt.ask("I'm in a hurry")
        self.assertEqual(dict(self.model.last.preferences)['verbosity'],'concise')
        self.rt.ask('no rush')
        self.assertEqual(dict(self.model.last.preferences)['verbosity'],'detailed')
        self.rt.set_situation('studying')
        self.rt.ask('hello')
        self.assertIn('practice',self.model.last.behaviour.response_hint)

    def test_habits_and_proactive_suggestions(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('Explain Python')
            self.now+=timedelta(days=1)
        p=self.rt.behaviour_profile()
        self.assertEqual(p.habits[0].activity,'coding')
        self.assertEqual(p.habits[0].days,3)
        self.assertEqual(p.suggestions[0].activity,'coding')
        self.rt.ask('Explain Python')
        self.assertEqual(self.rt.behaviour_profile().suggestions,())

    def test_repeated_same_day_not_habit(self):
        self.enable()
        for _ in range(8):
            self.rt.ask('Explain Python')
        self.assertEqual(self.rt.behaviour_profile().habits,())

    def test_retention(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('keep it short')
            self.rt.ask('Explain Python')
            self.now+=timedelta(days=1)
        self.now+=timedelta(days=31)
        p=self.rt.behaviour_profile()
        self.assertEqual(p.style,())
        self.assertEqual(p.habits,())

    def test_communication_profile_not_personality_diagnosis(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('use examples')
            self.rt.ask('be direct')
        self.rt.ask('hello')
        self.assertEqual(dict(self.model.last.behaviour.style)['explanation'],'examples')
        self.assertEqual(dict(self.model.last.behaviour.style)['interaction'],'direct')
        self.assertNotIn('explanation',dict(self.model.last.preferences))

    def test_disable_erases_profile(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('be brief')
        self.rt.configure_behaviour(False)
        self.rt.configure_behaviour(True,consent=True)
        p=self.rt.behaviour_profile()
        self.assertEqual(p.style,())
        self.assertEqual(p.history,())

    def test_model_replacement_and_legacy_filter(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('be brief')
        old=Backend('legacy')
        self.rt.install_test_model(ModelProfile('legacy',frozenset({'conversation','context','memory'})),old)
        self.rt.ask('hello')
        self.assertIsNone(old.last.behaviour)
        self.assertEqual(dict(old.last.preferences)['verbosity'],'concise')
        new=Backend('new')
        self.rt.install_test_model(ModelProfile('new',CAPS),new)
        self.rt.ask('hello')
        self.assertEqual(dict(new.last.behaviour.style)['verbosity'],'concise')

    def test_behaviour_readiness_requirement(self):
        rt=AdaptiveRuntime(self.root)
        request=ModelRequest('Explain sorting',(),(Memory('sorting','array','fact','user'),),
                             ContextSession().analyze('Explain sorting'),BehaviourContext())
        rt.configure_readiness((Probe('p',request,lambda reply:reply.text=='candidate'),),require_behaviour=True)
        old=Backend('old')
        self.assertFalse(rt.assess_model(ModelProfile('old',CAPS-{'behaviour'},experimental=False),old).eligible)
        new=Backend('new')
        report=rt.assess_model(ModelProfile('new',CAPS,experimental=False),new)
        self.assertTrue(rt.activate_model(report,approved=True))

    def test_suggestions_do_not_execute(self):
        self.enable()
        for _ in range(3):
            self.rt.ask('Explain Python')
            self.now+=timedelta(days=1)
        self.assertTrue(self.rt.behaviour_profile().suggestions)
        self.assertEqual(self.rt.report().execution_verification.total,0)
        self.assertEqual(self.rt.unresolved_executions(),())
