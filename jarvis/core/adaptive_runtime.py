"""Unified local adaptive runtime. Normal mode has no experimental backend.

One trusted host and one local user per data directory. No legacy migration.
"""
from pathlib import Path
from threading import RLock
from .adaptive_core import AdaptiveCore, ExperienceStore
from .adaptive_context import ContextSession
from .adaptive_memory import AdaptiveMemory
from .adaptive_learning import AdaptiveLearning
from .adaptive_behaviour import BehaviourEngine
from .adaptive_evaluation import AdaptiveEvaluation
from .adaptive_execution import ExecutionEngine, Action, Review, ExecutionResult
from .adaptive_stability import RuntimeJournal, Health, database_ok, backup_database
from .adaptive_planning import Plan, Step
from .adaptive_tools import text_stats_tool, create_note_tool
from .model_contract import ModelSlot, ModelProfile
from .model_readiness import ModelReadiness
from uuid import uuid4


class AdaptiveRuntime:
    def __init__(self, root, *, test_only=False, allow_notes=False):
        if type(test_only) is not bool or type(allow_notes) is not bool:
            raise ValueError('Explicit boolean runtime settings required')
        # Test and normal data are always separated, even with the same base.
        self.root = Path(root) / ('test' if test_only else 'normal')
        self.root.mkdir(parents=True,exist_ok=True)
        self._test_only=test_only
        self._lock=RLock()
        path=self.root/'adaptive.db'
        self._db_path=path
        if path.exists() and not database_ok(path):
            raise RuntimeError('Existing database failed integrity check; inspect or restore offline')
        self.store=ExperienceStore(path)
        self.memory=AdaptiveMemory(path)
        self.learning=AdaptiveLearning(path)
        self.behaviour=BehaviourEngine(path)
        self.evaluation=AdaptiveEvaluation(path)
        self.context=ContextSession()
        self.slot=ModelSlot(allow_experimental=test_only)
        self.workspace=self.root/'notes'
        tools=[text_stats_tool()]
        if allow_notes:
            self.workspace.mkdir(exist_ok=True)
            tools.append(create_note_tool(self.workspace))
        self.execution=ExecutionEngine(tuple(tools),max_risk=1 if allow_notes else 0)
        self.core=AdaptiveCore(self.store,None,scope='local',memory=self.memory,
                               learning=self.learning,evaluation=self.evaluation,
                               context=self.context,execution=self.execution,behaviour=self.behaviour)
        self._readiness=None
        self.journal=RuntimeJournal(path)

    def install_test_model(self, profile: ModelProfile, backend):
        with self._lock:
            if not self._test_only or not isinstance(profile,ModelProfile) or not profile.experimental:
                raise PermissionError('Experimental installation requires isolated test mode')
            self.slot.install(profile,backend)
            self.core.model=self.slot

    def configure_readiness(self, probes, *, max_seconds=30.0, require_behaviour=False):
        with self._lock:
            if self._test_only:
                raise PermissionError('Production activation disabled in test mode')
            if type(require_behaviour) is not bool:
                raise ValueError('Expected boolean')
            required={'conversation','context','memory'}
            if require_behaviour:
                required.add('behaviour')
            self._readiness=ModelReadiness(self.slot,probes,max_seconds=max_seconds,required=frozenset(required))

    def assess_model(self,profile,backend):
        with self._lock:
            if self._readiness is None:
                raise RuntimeError('Configure readiness probes first')
            return self._readiness.assess(profile,backend)

    def activate_model(self,report,*,approved):
        with self._lock:
            if self._readiness is None:
                raise RuntimeError('Configure readiness probes first')
            activated=self._readiness.activate(report,approved=approved)
            if activated:
                self.core.model=self.slot
            return activated

    def ask(self,text):
        with self._lock:
            return self.core.handle(text)

    def clear_session(self):
        with self._lock:
            self.context.clear()
            self.behaviour.clear_session()

    def configure_behaviour(self,enabled,*,consent=False):
        with self._lock:
            self.behaviour.configure(enabled,consent=consent)

    def behaviour_profile(self):
        with self._lock:
            return self.behaviour.snapshot()

    def set_situation(self,situation):
        with self._lock:
            self.behaviour.set_situation(situation)

    def correct_style(self,turn_id,name,value,*,confirmed=False):
        """Style-specific feedback, distinct from generic answer acceptance."""
        with self._lock:
            if not self.behaviour.enabled or confirmed is not True:
                raise PermissionError('Behaviour opt-in and explicit correction required')
            from contextlib import closing
            import sqlite3
            with closing(sqlite3.connect(self._db_path)) as db:
                row=db.execute("SELECT 1 FROM adaptive_turns WHERE id=? AND status='answered'",(turn_id,)).fetchone()
            if row is None:
                raise ValueError('Correction requires an answered turn')
            self.behaviour.observe_style(name,value,confirmed=True,event_id=turn_id)

    def remember(self,key,value,*,consent=False,ttl_seconds=None):
        with self._lock:
            self.memory.remember('local',key,value,consent=consent,ttl_seconds=ttl_seconds)

    def recall(self,query):
        with self._lock:
            return self.memory.recall('local',query)

    def forget(self,key):
        with self._lock:
            return self.memory.forget('local',key)

    def set_preference(self,name,value):
        with self._lock:
            self.store.set_preference(name,value)

    def feedback(self,turn_id,*,accepted):
        with self._lock:
            self.core.record_feedback(turn_id,accepted)

    def observe_style(self,event_id,name,value,*,accepted,confirmed=False):
        with self._lock:
            return self.learning.observe('local',event_id,name,value,accepted=accepted,confirmed=confirmed)

    def propose_style(self,name):
        with self._lock:
            return self.learning.propose('local',name)

    def apply_style(self,proposal,*,approved):
        with self._lock:
            if proposal.scope!='local':
                raise PermissionError('Invalid runtime scope')
            return self.learning.apply(proposal,approved=approved)

    def report(self):
        with self._lock:
            return self.core.evaluate_performance()

    def prepare_task(self,tool,args):
        """Host-selected bounded tools, never parsed from model output."""
        with self._lock:
            if tool not in ('text_stats','create_note'):
                raise ValueError('Unsupported task')
            plan=Plan(uuid4().hex,'Explicit local task',(Step('task',tool),))
            decision=self.core.decide((plan,))
            return self.core.prepare_execution(decision.plan,(Action('task',tool,tuple(args)),))

    def health(self):
        with self._lock:
            ok=database_ok(self._db_path)
            try:
                unresolved=len(self.journal.unresolved()) if ok else None
            except Exception:
                unresolved=None
            profile=self.slot.profile
            return Health(ok,unresolved,profile.version if profile else None,
                          self._test_only,self.core.evaluation_errors)

    def backup(self):
        with self._lock:
            return backup_database(self._db_path,self.root/'backups')

    def unresolved_executions(self):
        with self._lock:
            return self.journal.unresolved()

    def acknowledge_execution(self,token,*,confirmed=False):
        with self._lock:
            return self.journal.acknowledge(token,confirmed=confirmed)

    def execute(self,review,*,approved):
        with self._lock:
            if not isinstance(review,Review) or type(approved) is not bool:
                raise ValueError('Explicit review and approval required')
            if not approved:
                return self.core.execute_review(review,approved=False)
            if not self.execution.is_pending_review(review):
                return ExecutionResult('invalid_review')
            if self.journal.unresolved():
                raise RuntimeError('Inspect unresolved execution before new approved actions')
            if not self.journal.begin(review.token):
                return ExecutionResult('invalid_review')
            # If execution or final persistence is interrupted, leave pending.
            # Do not retry: side effects may already have occurred.
            result=self.core.execute_review(review,approved=True)
            self.journal.finish(review.token,result.status)
            return result
