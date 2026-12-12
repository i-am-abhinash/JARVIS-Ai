# Adaptive architecture v0.6 — learning foundation

The learning subsystem records explicitly confirmed style feedback in a scoped
SQLite table. It deduplicates event IDs per preference and scope. Current
adaptation is limited to verbosity (concise/detailed) and tone (formal/casual).

A proposed learned default requires at least five supporting observations
and support from at least 80% of all observations for that preference.
This threshold is a policy choice, not an accuracy or confidence estimate.
The trusted host must present the proposal and obtain explicit user approval.
Altered, consumed or stale proposals are rejected. Pending proposals are
in-memory; use one learning instance per trusted host, serialized calls.
Approved defaults persist across restarts and compatible model replacements.
Explicit user preferences always override learned defaults. Reset can remove
active learned defaults, optionally deleting their evidence as well.

The cognitive core optionally supplies effective preferences through the
existing ModelRequest contract. No model architecture change is needed for
compatible backends. The coding-only test model does not use style settings.
No raw prompts are stored by this subsystem, no automatic training or model
weight modification occurs, and no permission or execution policy can be
learned. Observations are trusted host inputs, not independently verified
events; their IDs are not authenticated against actual conversation turns.
No automatic harvesting of model output or implicit user behavior occurs.

## Regression gate

84 tests: 69 prior and 15 new learning cases, including consent, insufficient
and conflicting evidence, duplicate suppression, approval, stale proposals,
scope isolation, reset, persistence, explicit preference priority and model
replacement. Run:

    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Check the actual GitHub Actions conclusions before approving the milestone.
The final model must still pass actual inference and adaptation-quality tests.

## Remaining work

No general semantic learning, plan-quality learning, automatic evidence
collection, learned decision-policy optimization or neural continual learning
yet. The normal desktop application and legacy storage remain unchanged.
The host approval UI, event provenance, multi-process synchronization, evidence
retention and broader quality evaluation are future work. The development
branch and current model remain experimental, not production integration.
