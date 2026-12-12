"""Model-independent, local-first cognitive core (experimental v0.1)."""
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Protocol
from uuid import uuid4
import sqlite3
from contextlib import closing
from .adaptive_memory import AdaptiveMemory, Memory
from .adaptive_context import ContextSession, ContextSnapshot
from .adaptive_planning import Plan, Decision, choose
from .adaptive_execution import Action, ExecutionEngine, Review, ExecutionResult
from .adaptive_learning import AdaptiveLearning
from .adaptive_evaluation import AdaptiveEvaluation, Report
from .adaptive_behaviour import BehaviourEngine, BehaviourContext, style_cue


@dataclass(frozen=True)
class ModelRequest:
    text: str
    preferences: tuple[tuple[str, str], ...]
    memories: tuple[Memory, ...] = ()
    context: ContextSnapshot | None = None
    behaviour: BehaviourContext | None = None


@dataclass(frozen=True)
class ModelReply:
    text: str
    model_version: str


class IntelligenceModel(Protocol):
    def respond(self, request: ModelRequest) -> ModelReply: ...


@dataclass(frozen=True)
class Turn:
    id: str
    status: str
    text: str
    model_version: str | None = None


class ExperienceStore:
    """Separate SQLite storage; no raw prompts or model responses persisted."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS adaptive_turns (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    model_version TEXT,
                    accepted INTEGER CHECK (accepted IN (0, 1))
                );
                CREATE TABLE IF NOT EXISTS adaptive_preferences (
                    name TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)

    def preferences(self) -> tuple[tuple[str, str], ...]:
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(db.execute(
                "SELECT name, value FROM adaptive_preferences ORDER BY name"
            ).fetchall())

    def set_preference(self, name: str, value: str) -> None:
        # Explicit user choices only; do not infer or grant permissions.
        options = {"verbosity": {"concise", "detailed"},
                   "tone": {"formal", "casual"}}
        if value not in options.get(name, set()):
            raise ValueError("Unsupported preference")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO adaptive_preferences VALUES (?, ?) "
                "ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                (name, value),
            )

    def record(self, turn: Turn) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO adaptive_turns VALUES (?, ?, ?, NULL)",
                       (turn.id, turn.status, turn.model_version))

    def feedback(self, turn_id: str, accepted: bool) -> None:
        if type(accepted) is not bool:
            raise ValueError("Feedback must be boolean")
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute(
                "UPDATE adaptive_turns SET accepted=? WHERE id=? AND status='answered'",
                (int(accepted), turn_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Feedback requires a recorded answered turn")

    def feedback_counts(self) -> tuple[int, int]:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT COALESCE(SUM(accepted=1),0), "
                "COALESCE(SUM(accepted=0),0) FROM adaptive_turns"
            ).fetchone()
            return tuple(row)


class AdaptiveCore:
    """Pure conversation orchestration: never executes model-generated actions."""

    def __init__(self, store: ExperienceStore, model: IntelligenceModel | None = None,
                 *, memory: AdaptiveMemory | None = None, scope: str | None = None,
                 context: ContextSession | None = None, execution: ExecutionEngine | None = None,
                 learning: AdaptiveLearning | None = None, evaluation: AdaptiveEvaluation | None = None,
                 behaviour: BehaviourEngine | None = None):
        if memory is not None:
            memory._scope(scope)
        if learning is not None:
            learning._scope(scope)
        if evaluation is not None:
            evaluation._validate(scope, "init")
        if memory is None and learning is None and evaluation is None and scope is not None:
            raise ValueError("Scope requires memory, learning or evaluation")
        self.store = store
        self.model = model
        self.memory = memory
        self.scope = scope
        self.context = context
        self.execution = execution
        self.learning = learning
        self.evaluation = evaluation
        self.evaluation_errors = 0
        self.behaviour = behaviour
        self.behaviour_errors = 0

    def _record_evaluation(self, event_id, kind, status, version=None):
        if self.evaluation is not None:
            try:
                self.evaluation.record(self.scope, event_id, kind, status, version)
            except Exception:
                # Telemetry must not disguise an already completed action as a failure.
                self.evaluation_errors += 1

    def evaluate_performance(self, *, limit=100) -> Report:
        if self.evaluation is None:
            raise ValueError('Evaluation is disabled')
        return self.evaluation.report(self.scope, limit=limit)

    def record_feedback(self, turn_id: str, accepted: bool):
        if type(accepted) is not bool:
            raise ValueError("Feedback must be boolean")
        if self.evaluation is not None and Path(self.store.path).resolve() == self.evaluation.path.resolve():
            self.evaluation._validate(self.scope, turn_id)
            # The unified runtime uses one database: update both ledgers atomically.
            with closing(sqlite3.connect(self.store.path)) as db, db:
                cur = db.execute("UPDATE evaluation_events SET accepted=? WHERE scope=? AND event_id=? AND kind='response' AND status='answered'",
                                 (int(accepted), self.scope, turn_id))
                if cur.rowcount != 1:
                    raise ValueError("Feedback requires an answered event")
                cur = db.execute("UPDATE adaptive_turns SET accepted=? WHERE id=? AND status='answered'",
                                 (int(accepted), turn_id))
                if cur.rowcount != 1:
                    raise ValueError("Feedback requires a recorded answered turn")
            return
        if self.evaluation is not None:
            # Validate scope membership before changing legacy feedback.
            self.evaluation.feedback(self.scope, turn_id, accepted=accepted)
        self.store.feedback(turn_id, accepted)

    def effective_preferences(self) -> tuple[tuple[str, str], ...]:
        learned = dict(self.learning.preferences(self.scope)) if self.learning is not None else {}
        # Explicit user settings always take priority over learned defaults.
        learned.update(self.store.preferences())
        return tuple(sorted(learned.items()))

    def decide(self, proposals: tuple[Plan, ...], *, max_risk=0,
               max_effort=3200) -> Decision | None:
        """Evaluate explicit proposals independently of the installed model."""
        return choose(proposals, max_risk=max_risk, max_effort=max_effort)

    def prepare_execution(self, plan: Plan, actions: tuple[Action, ...]) -> Review:
        """Trusted host API; never invoked by handle or the model adapter."""
        if self.execution is None:
            raise PermissionError("Execution is disabled")
        return self.execution.prepare(plan, actions)

    def execute_review(self, review: Review, *, approved: bool) -> ExecutionResult:
        if self.execution is None:
            raise PermissionError("Execution is disabled")
        result = self.execution.execute(review, approved=approved)
        self._record_evaluation(uuid4().hex, 'execution', result.status)
        return result

    def handle(self, text: str) -> Turn:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Input must contain text")
        turn_id = uuid4().hex
        snapshot = self.context.analyze(text) if self.context is not None else None
        behaviour = None
        if self.behaviour is not None:
            try:
                behaviour = self.behaviour.snapshot(text, snapshot)
            except Exception:
                self.behaviour_errors += 1
        if snapshot is not None and snapshot.needs_clarification:
            message = ("Desktop actions are not enabled in this core." if snapshot.intent == "action_request"
                       else "Please clarify your request or specify a topic.")
            turn = Turn(turn_id, "clarification_required", message)
        elif self.model is None:
            turn = Turn(turn_id, "model_unavailable",
                        "No intelligence model is connected.")
        else:
            try:
                query = (text + " " + snapshot.retrieval_query)[:8192] if snapshot is not None else text
                memories = self.memory.recall(self.scope, query) if self.memory is not None else ()
                preferences = dict(self.effective_preferences())
                if behaviour is not None:
                    # Recent consented evidence supersedes old learned defaults,
                    # explicit persistent settings supersede inferred preferences.
                    preferences.update((k,v) for k,v in behaviour.style if k in ('verbosity','tone'))
                    preferences.update(self.store.preferences())
                    if behaviour.situation == 'in a hurry':
                        preferences['verbosity'] = 'concise'
                    cue = style_cue(text)
                    if cue and cue[0] in ('verbosity','tone'):
                        preferences[cue[0]] = cue[1]
                    # Keep the optional rich profile consistent with effective settings.
                    profile_style = dict(behaviour.style)
                    profile_style.update(preferences)
                    behaviour = replace(behaviour, style=tuple(sorted(profile_style.items())))
                reply = self.model.respond(ModelRequest(text, tuple(sorted(preferences.items())),
                                                        memories, snapshot, behaviour))
                if (not isinstance(reply, ModelReply)
                        or not isinstance(reply.text, str) or not reply.text.strip()
                        or not isinstance(reply.model_version, str)
                        or not reply.model_version.strip()):
                    raise ValueError("Invalid model reply")
                turn = Turn(turn_id, "answered", reply.text, reply.model_version)
            except Exception:
                turn = Turn(turn_id, "model_error", "The intelligence model failed.")
        self.store.record(turn)
        self._record_evaluation(turn.id, 'response', turn.status, turn.model_version)
        if self.context is not None and snapshot is not None and turn.status == "answered":
            self.context.observe(snapshot)
        if self.behaviour is not None:
            try:
                self.behaviour.observe_turn(text, turn, snapshot)
            except Exception:
                self.behaviour_errors += 1
        return turn
