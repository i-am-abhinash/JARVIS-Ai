# Adaptive architecture v0.4 — planning and model compatibility

## Permanent compatibility requirement

The completed custom model must be replaceable through a compatible adapter
without rewriting JARVIS memory, preferences, context, feedback, or planning.
Model weights, tokenizers, training frameworks and inference runtimes remain
outside the core. A change in major contract or unsupported modality may require
an extension, with backwards-compatible defaults wherever possible.

The core-facing ModelRequest/ModelReply contract and ModelSlot accept versioned
profiles with explicitly declared capabilities. Installation checks the contract
major, experimental policy, and callable interface before replacing the active
backend. Version mismatches and unsupported requests fail closed; no automatic
fallback, download, or execution. Capability declarations are not proof of
model quality. Only trusted application code may install an adapter.
Swapping preserves external state and can be reversed by reinstalling the
previous adapter. The slot is in-process, not a persistent model registry.
The manual experimental runner uses this slot; experimental installation is
disabled by default. Existing direct adapters remain supported for compatibility.

## Planning

The model-independent core.decide API accepts explicit candidate plans for
one objective. It validates identifiers, duplicate steps, bounded sizes,
missing dependencies and cycles; topologically orders tasks and ranks eligible
plans by supplied risk, effort and deterministic ID. No automatic generation
of plans, action execution, or real-world safety inference occurs here.
Risk estimates are caller-supplied and cannot authorize future actions.

## Release gates

- All previous and new regression tests must pass on Linux and Windows.
- Model replacement must preserve stored preferences, memory, feedback and
  active session context, with rollback and rejection of incompatible adapters.
- The final custom model must pass adapter conformance, real inference, quality,
  context and resource benchmarks before production use.
- Test-only model stays disconnected from the normal desktop application.

The suite now contains 48 test methods: 30 previous, 8 contract and 10 planning.
Run from the repository root:
    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Check actual GitHub Actions results before claiming success. The contract
tests use simulated backends. They cannot establish compatibility with
an unfinished model or accuracy of real neural output.
