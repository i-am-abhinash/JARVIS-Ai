# Adaptive architecture v0.9 — unified runtime foundation

AdaptiveRuntime composes the cognitive core, scoped memory, session context,
planning, controlled execution, learning, evaluation and model slot.
A normal runtime starts without a model. Production activation requires a
readiness assessment and explicit approval through the host API. Test mode
accepts experimental models only and uses its own database and workspace.
Normal and test data use different directories. Neither loads a model
automatically after restart; memory, learning and evaluation state persist.
This runtime is for one trusted host/local user, not multi-user authentication.

The PyQt6 development lab is a separate entry point, not the legacy main.py.
It exposes request submission, explicit memory storage/recall/deletion,
feedback, clearing temporary context, performance reporting and reviewed
text statistics. A worker thread handles inference; UI actions are disabled
while a request is in flight. No generated code is executed. The lab uses
test mode exclusively. The normal production desktop UI, voice, tray,
proactive services and broader legacy desktop actions remain unchanged.

From the repository root, with PyQt6 installed:
    python adaptive_lab.py

To test a trusted, locally extracted V0.4 coding model:
    python adaptive_lab.py --model-entrypoint "<path to unified_v04.py>" --model-python "<model environment Python>" --model-version v0.4-test

The coding model expects structured JSON with name, args, instruction and
language (python or c); no execution cases. The existing manual CLI runner
now routes through the same unified runtime with temporary test storage.
The lab has persistent local test data by default at data/adaptive_lab/test.
Do not store sensitive values; this database is not encrypted.

The host API also supports approved text-note creation in a dedicated
workspace (off by default), explicit style adaptation proposals, and
guarded model readiness activation. Those functions are not all exposed
in the lab UI. The runtime serializes host calls with a lock; it does not
provide cross-process locking, crash recovery, persistent execution journaling,
arbitrary tool timeouts or automatic model training.

## Verification

131 adaptive regression tests (118 previous + 13 runtime tests) and
two offscreen Windows PyQt6 lab smoke tests are configured in CI.
The runtime tests use actual SQLite, bounded file creation, text statistics,
simulated model replacements and a subprocess protocol fixture. They do
not establish real model inference quality or complete desktop readiness.

    python -m unittest discover -s tests -p "test_adaptive_*.py" -v
    python -m pip install PyQt6
    python -m unittest discover -s tests -p "test_desktop_lab.py" -v

Consult actual workflow conclusions. The final custom model must pass
artifact identity, adapter, independent accuracy and resource checks
before production activation. Do not merge this as a complete production
release until desktop migration and end-to-end hardware validation are done.
