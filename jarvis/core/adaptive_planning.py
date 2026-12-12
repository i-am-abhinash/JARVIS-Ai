"""Deterministic proposal validation and decision support, never execution."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Step:
    id: str
    description: str
    depends_on: tuple[str, ...] = ()
    effort: int = 1
    risk: int = 0


@dataclass(frozen=True)
class Plan:
    id: str
    goal: str
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class Decision:
    plan: Plan
    ordered_steps: tuple[Step, ...]
    effort: int
    risk: int


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value)


def evaluate(plan: Plan) -> Decision:
    if (not isinstance(plan, Plan) or not _identifier(plan.id)
            or not isinstance(plan.goal, str) or not plan.goal.strip()
            or len(plan.goal) > 2048 or not isinstance(plan.steps, tuple)
            or not 1 <= len(plan.steps) <= 32):
        raise ValueError('Invalid plan')
    by_id = {}
    for step in plan.steps:
        if (not isinstance(step, Step) or not _identifier(step.id)
                or step.id in by_id or not isinstance(step.description, str)
                or not step.description.strip() or len(step.description) > 2048
                or not isinstance(step.depends_on, tuple)
                or not all(_identifier(dep) for dep in step.depends_on)
                or len(set(step.depends_on)) != len(step.depends_on)
                or type(step.effort) is not int or not 1 <= step.effort <= 100
                or type(step.risk) is not int or not 0 <= step.risk <= 3):
            raise ValueError('Invalid or duplicate step')
        by_id[step.id] = step
    for step in plan.steps:
        if any(dep not in by_id for dep in step.depends_on):
            raise ValueError('Unknown dependency')
    remaining = dict(by_id)
    done = set()
    ordered = []
    while remaining:
        ready = [step for step in remaining.values() if set(step.depends_on) <= done]
        if not ready:
            raise ValueError('Cyclic dependency')
        for step in sorted(ready, key=lambda s: s.id):
            ordered.append(step)
            done.add(step.id)
            del remaining[step.id]
    return Decision(plan, tuple(ordered), sum(s.effort for s in ordered),
                    max(s.risk for s in ordered))


def choose(plans: tuple[Plan, ...], *, max_risk=0, max_effort=3200) -> Decision | None:
    """Rank caller-supplied proposals for the exact same objective.

    Risk/effort are supplied estimates, not measured safety or authorization.
    No actions are dispatched. Any malformed candidate fails the whole request.
    """
    if (not isinstance(plans, tuple) or not 1 <= len(plans) <= 16
            or type(max_risk) is not int or not 0 <= max_risk <= 3
            or type(max_effort) is not int or not 1 <= max_effort <= 3200):
        raise ValueError('Invalid selection constraints')
    decisions = tuple(evaluate(plan) for plan in plans)
    if len({d.plan.id for d in decisions}) != len(decisions):
        raise ValueError('Duplicate plan IDs')
    if len({d.plan.goal for d in decisions}) != 1:
        raise ValueError('Plans must address the same goal')
    eligible = [d for d in decisions if d.risk <= max_risk and d.effort <= max_effort]
    return min(eligible, key=lambda d: (d.risk, d.effort, d.plan.id), default=None)
