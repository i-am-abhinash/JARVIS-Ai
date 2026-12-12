"""Opt-in candidate evaluation and guarded replacement of model backends.

Host-supplied fixtures and verifiers establish limited measured quality.
Never execute generated text. No model downloads or implicit activation.
"""
from dataclasses import dataclass
from math import isfinite
from time import monotonic
from typing import Callable
from threading import RLock
from uuid import uuid4
from .adaptive_core import ModelRequest, ModelReply
from .model_contract import ModelProfile, ModelSlot, CAPABILITIES


@dataclass(frozen=True)
class Probe:
    id: str
    request: ModelRequest
    verify: Callable[[ModelReply], bool]


@dataclass(frozen=True)
class ProbeResult:
    id: str
    status: str
    elapsed: float


@dataclass(frozen=True)
class Readiness:
    token: str
    profile: ModelProfile
    results: tuple[ProbeResult, ...]
    eligible: bool


class ModelReadiness:
    """Trusted, serial host workflow. In-process probes are not a sandbox.

    Slow responses can be rejected after completion, not interrupted here.
    For actual timeouts the adapter must enforce its own inference deadline.
    """
    def __init__(self, slot: ModelSlot, probes: tuple[Probe, ...], *,
                 required=frozenset({'conversation','context','memory'}),
                 max_seconds=30.0, clock=monotonic):
        if not isinstance(slot,ModelSlot):
            raise ValueError('Expected model slot')
        if not isinstance(probes,tuple) or not 1<=len(probes)<=100:
            raise ValueError('Expected bounded nonempty probe suite')
        ids=set()
        for probe in probes:
            if (not isinstance(probe,Probe) or not isinstance(probe.id,str)
                    or not probe.id.strip() or len(probe.id)>128 or probe.id in ids
                    or not isinstance(probe.request,ModelRequest) or not callable(probe.verify)):
                raise ValueError('Invalid or duplicate probe')
            ids.add(probe.id)
        if (not isinstance(required,frozenset) or not required
                or not required<=CAPABILITIES):
            raise ValueError('Invalid required capabilities')
        if type(max_seconds) not in (int,float) or not isfinite(max_seconds) or max_seconds<=0:
            raise ValueError('Invalid latency limit')
        self._slot=slot
        self._probes=probes
        self._required=required
        self._max_seconds=max_seconds
        self._clock=clock
        self._pending=None
        self._lock=RLock()

    def assess(self, profile: ModelProfile, backend) -> Readiness:
        with self._lock:
            self._pending=None
            active_revision=self._slot.revision
            temporary=ModelSlot(allow_experimental=True)
            temporary.install(profile,backend)
            results=[]
            for probe in self._probes:
                start=self._clock()
                try:
                    reply=temporary.respond(probe.request)
                    if not isinstance(reply.text,str) or not reply.text.strip():
                        raise ValueError('Empty response')
                    status='passed' if probe.verify(reply) is True else 'incorrect'
                except Exception:
                    status='error'
                elapsed=max(0.0,self._clock()-start)
                if elapsed>self._max_seconds:
                    status='slow'
                results.append(ProbeResult(probe.id,status,elapsed))
            # Every required modality must be exercised by at least one probe.
            # This verifies coverage of inputs, not adequacy of the verifier.
            exercised=set()
            for probe in self._probes:
                req=probe.request
                if req.context and req.context.intent=='coding' and req.context.language:
                    exercised.add('structured_coding')
                else:
                    exercised.add('conversation')
                if req.context is not None:
                    exercised.add('context')
                if req.memories:
                    exercised.add('memory')
                if req.behaviour is not None:
                    exercised.add('behaviour')
            eligible=(not profile.experimental and self._required<=profile.capabilities
                      and self._required<=exercised
                      and all(r.status=='passed' for r in results))
            report=Readiness(uuid4().hex,profile,tuple(results),eligible)
            self._pending=(report,backend,active_revision)
            return report

    def activate(self, report: Readiness, *, approved: bool) -> bool:
        if type(approved) is not bool or not isinstance(report,Readiness):
            raise ValueError('Explicit approval required')
        with self._lock:
            if self._pending is None or self._pending[0]!=report:
                return False
            _,backend,revision=self._pending
            self._pending=None
            if not approved or not report.eligible:
                return False
            return self._slot.install_if_revision(report.profile,backend,revision)
