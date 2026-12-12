# JARVIS adaptive architecture v1.0 release candidate

This is the architectural foundation release candidate, not an independently
intelligent production assistant. The final custom model is still under
development. Experimental inference is strictly opt-in and test-only.

## Stabilization

- Validate existing SQLite integrity before initializing runtime stores.
  A corrupt database is not silently replaced.
- Create consistent, uniquely named SQLite snapshots in the mode-specific
  backups directory. Backups include explicit remembered values, are not
  encrypted and require the same privacy care as the database.
- Atomically update feedback ledgers when evaluation and experience use
  the unified database. Separate legacy databases still use separate writes.
- Record approved execution attempts before dispatch and persist their
  outcome after completion. Interrupted or uncommitted outcomes remain
  pending across restart. Block new approved actions until the host inspects
  and explicitly acknowledges the unresolved record. No automatic retry,
  rollback, or guarantee of exactly-once external side effects.
- Expose integrity, model availability, unresolved records and telemetry
  errors through runtime health and the isolated desktop lab. Health always
  reports production_ready=false in this release candidate.
- Add START_ADAPTIVE.bat for Windows. PyQt6 and Python 3.10+ must be installed.
  No external LLM is required to exercise model-independent features.

## Run

    python -m pip install PyQt6
    python adaptive_lab.py

On Windows, START_ADAPTIVE.bat launches the same lab. See ADAPTIVE_V09_STATUS.md
and EXPERIMENTAL_MODEL_TESTING.md for opt-in coding-model invocation.
The legacy main.py and its services are unchanged.

## Recovery

If integrity checks fail, stop all processes using the affected database.
Preserve the damaged file and any SQLite sidecar files. Inspect a known-good
backup with PRAGMA quick_check before an offline restore. A backup covers
the database only, not note files or models. Never restore over a live
database or blindly replay journal entries; inspect possible external effects.
Deletion is logical and does not remove historical backups.

## Verification gate

141 adaptive tests (131 previous + 10 stabilization tests), plus three
Windows offscreen PyQt6 lab smoke tests. Use the existing GitHub Actions
workflow and inspect actual conclusions. The interruption tests simulate
storage failure and restart; no actual power-loss or disk-failure testing
has been performed. No cross-process lock or hostile-process sandbox exists.

## Requirements before production

1. Identify the final model artifact and verify trusted expected hashes.
2. Implement its adapter using the stable ModelRequest/ModelReply contract.
3. Run actual inference, independent correctness, memory/context use,
   multilingual and latency/resource benchmarks on target hardware.
4. Require passing readiness probes and explicit activation approval;
   keep experimental profiles out of the normal runtime.
5. Validate desktop, voice and legacy action migration behind the new policy,
   user-facing permissions, cancellation and comprehensive recovery.
6. Review data protection, backup retention and installation on target Windows.

Compatible text backends should not require rewriting the existing engines.
A new modality or contract major may need extensions. Model weights and
architecture remain independent. No claim of general intelligence accuracy,
production readiness or guaranteed future compatibility is made.
