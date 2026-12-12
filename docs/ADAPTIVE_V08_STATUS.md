# Adaptive architecture v0.8 — model integration readiness

The cognitive core continues to use the versioned ModelRequest/ModelReply
interface. A trusted host may assess a proposed adapter in a temporary model
slot before changing the active slot. Candidate assessment uses bounded
caller-supplied probes and independent verifier callbacks. It measures
response latency and rejects failed, incorrect, slow, empty or wrong-version
replies. Default production eligibility requires conversation, context and
memory capabilities, plus probe inputs exercising every required capability.
Capability coverage is not proof of quality; verifiers and benchmark selection
remain the host's responsibility.

Experimental profiles cannot be promoted by the readiness gate even if
all probes pass. An eligible result requires explicit host approval and
is single-use. ModelSlot revision checking prevents a stale assessment from
overwriting a later installation. New assessments invalidate earlier pending
reports. Activation retains the same cognitive core, memory, preferences,
learning, evaluation and execution state; the existing trusted installation
API remains available for backwards compatibility and manual recovery.

The readiness service is not a security sandbox. Probes run trusted adapter
code in process, and a slow probe can only be rejected after it returns.
Adapters must enforce real inference timeouts. Assessment uses the same
backend object subsequently installed; use isolated test fixtures and
adapters that do not mutate production state. No artifact identity or weight
integrity verification is enforced by this layer. A trusted host must not
relabel an experimental model as production or bypass readiness during
normal activation. No automatic model download, weight update or code execution.

## Regression gate

118 test methods: 101 previous and 17 new model-readiness cases.
The model replacement test uses simulated adapters with the existing core and
persistent state. It does not establish final model accuracy or compatibility
with a model that has not yet been developed.

    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Check the actual GitHub Actions results. Real checkpoint tests, quality and
resource benchmarks, independently verified model artifact identity and
production desktop integration remain future work. The existing V0.4 coding
model is strictly for tests and is not enabled in the normal desktop path.

## Future model onboarding

Implement a compatible adapter in the model integration layer, declare the
supported capabilities and version, run conformance and independent
domain-quality probes, benchmark CPU/memory/latency, obtain host approval,
and activate through the readiness gate. No architectural rewrite is expected
for compatible text models; a new major contract or modality may require
backwards-compatible extensions.
