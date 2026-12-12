"""Explicit, model-independent execution of reviewed structured plans.

Trusted host code owns tool registration and approval. This is not a sandbox.
No model text, shell commands or Python code is evaluated.
"""
from dataclasses import dataclass
from threading import RLock
from typing import Callable
from uuid import uuid4
from time import monotonic
import re
from .adaptive_planning import Plan, evaluate


Args = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Action:
    step_id: str
    tool: str
    args: Args = ()


@dataclass(frozen=True)
class Tool:
    name: str
    risk: int
    validate: Callable[[dict[str, str]], bool]
    run: Callable[[dict[str, str]], str]
    verify: Callable[[dict[str, str], str], bool]


@dataclass(frozen=True)
class Review:
    token: str
    plan: Plan
    actions: tuple[Action, ...]
    risk: int


@dataclass(frozen=True)
class StepResult:
    step_id: str
    status: str
    output: str | None = None


@dataclass(frozen=True)
class ExecutionResult:
    status: str
    steps: tuple[StepResult, ...] = ()


def _name(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value)


class ExecutionEngine:
    def __init__(self, tools: tuple[Tool, ...], *, max_risk=0, ttl=120, clock=monotonic):
        if type(max_risk) is not int or not 0 <= max_risk <= 3:
            raise ValueError('Invalid risk policy')
        if type(ttl) is not int or not 1 <= ttl <= 600:
            raise ValueError('Invalid review expiry')
        self._tools = {}
        for tool in tools:
            if (not isinstance(tool, Tool) or not _name(tool.name) or tool.name in self._tools
                    or type(tool.risk) is not int or not 0 <= tool.risk <= 3
                    or not all(callable(f) for f in (tool.validate, tool.run, tool.verify))):
                raise ValueError('Invalid tool registration')
            self._tools[tool.name] = tool
        self._max_risk = max_risk
        self._ttl = ttl
        self._clock = clock
        self._pending = {}
        self._lock = RLock()

    def prepare(self, plan: Plan, actions: tuple[Action, ...]) -> Review:
        decision = evaluate(plan)
        if not isinstance(actions, tuple) or len(actions) != len(plan.steps):
            raise ValueError('Every step requires exactly one action')
        by_step = {}
        for action in actions:
            if (not isinstance(action, Action) or not _name(action.step_id)
                    or not _name(action.tool) or action.step_id in by_step
                    or not isinstance(action.args, tuple) or len(action.args) > 16):
                raise ValueError('Invalid or duplicate action')
            for pair in action.args:
                if (not isinstance(pair, tuple) or len(pair) != 2 or not _name(pair[0])
                        or not isinstance(pair[1], str) or len(pair[1]) > 8192):
                    raise ValueError('Invalid action argument')
            if len(dict(action.args)) != len(action.args):
                raise ValueError('Duplicate argument')
            tool = self._tools.get(action.tool)
            if tool is None:
                raise ValueError('Unknown tool')
            if tool.risk > self._max_risk:
                raise PermissionError('Tool exceeds host risk policy')
            if tool.validate(dict(action.args)) is not True:
                raise ValueError('Invalid tool arguments')
            by_step[action.step_id] = action
        if set(by_step) != {s.id for s in plan.steps}:
            raise ValueError('Action step mismatch')
        ordered = tuple(by_step[s.id] for s in decision.ordered_steps)
        risk = max(decision.risk, *(self._tools[a.tool].risk for a in ordered))
        if risk > self._max_risk:
            raise PermissionError('Plan exceeds host risk policy')
        review = Review(uuid4().hex, plan, ordered, risk)
        with self._lock:
            now = self._clock()
            self._pending = {k: v for k, v in self._pending.items() if v[1] > now}
            if len(self._pending) >= 64:
                raise RuntimeError('Too many pending reviews')
            self._pending[review.token] = (review, now + self._ttl)
        return review

    def is_pending_review(self, review: Review) -> bool:
        if not isinstance(review, Review):
            return False
        with self._lock:
            pending = self._pending.get(review.token)
            return pending is not None and pending[0] == review

    def execute(self, review: Review, *, approved: bool) -> ExecutionResult:
        # The approval flag must come from a trusted host after showing the exact review.
        if type(approved) is not bool or not isinstance(review, Review):
            raise ValueError('Explicit approval decision required')
        with self._lock:
            pending = self._pending.get(review.token)
            if pending is None or pending[0] != review:
                return ExecutionResult('invalid_review')
            del self._pending[review.token]
            if pending[1] <= self._clock():
                return ExecutionResult('expired')
        if not approved:
            return ExecutionResult('denied')
        results = []
        halted = False
        for action in review.actions:
            if halted:
                results.append(StepResult(action.step_id, 'skipped'))
                continue
            tool = self._tools[action.tool]
            args = dict(action.args)
            try:
                # Revalidate just before running to detect changed preconditions.
                if tool.validate(dict(args)) is not True:
                    raise ValueError('Tool precondition changed')
                output = tool.run(dict(args))
                if not isinstance(output, str) or len(output) > 16384:
                    raise ValueError('Invalid tool output')
                if tool.verify(dict(args), output) is not True:
                    results.append(StepResult(action.step_id, 'unverified'))
                    halted = True
                    continue
                results.append(StepResult(action.step_id, 'verified', output))
            except Exception:
                results.append(StepResult(action.step_id, 'failed'))
                halted = True
        return ExecutionResult('failed' if halted else 'verified', tuple(results))
