# Adaptive architecture v0.3 — contextual foundation

## Added
- Opt-in per-session ContextSession: deterministic English intent classification,
  explicit topic tracking, follow-up topic resolution and clarification.
- Structured Python/C coding requests retain their exact text for the existing
  test adapter. No new model capability is assumed.
- ModelRequest carries optional context and recalled memory. Follow-ups use
  the resolved topic for retrieval. The v0.4 coding adapter ignores these
  context/memory fields and still accepts structured coding requests only.
- Recognized action requests never execute; they return a disabled-action
  message. Other intents are not authority to act. No execution path added.
- Topics advance after a recorded answered turn, not on errors or clarification.
  Context is held in RAM, not persisted; callers must clear it when ending a
  session. Each caller must own its session. No automatic memory writes.
- Existing callers can omit context and retain v0.2 behavior.

## Regression
The suite includes 14 existing tests, 11 context tests and 5 subprocess
adapter fixture tests. Fixtures exercise the CLI contract, invalid JSON,
nonzero exit, timeout, and rejecting execution cases. They are not real model
accuracy or real checkpoint integration tests.

Run:
    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Use the separate manual test runner for trusted V0.4 checkpoints.
GitHub Actions runs the suite on Linux and Windows with Python 3.10 and 3.12.
Consult the actual workflow conclusion before approving this milestone.

## Limitations
Rule-based English intent and explicit topic tracking are not general NLU,
semantic reasoning, or multilingual understanding. Follow-up context is
not yet interpreted by the coding model. Topic tracking is not full chat
history. Model output is untrusted, and no code execution or automatic
training is enabled. Normal desktop application remains unchanged. The
development branch must not be merged as a production model integration.
