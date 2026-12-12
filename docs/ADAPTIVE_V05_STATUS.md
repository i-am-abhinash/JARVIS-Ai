# Adaptive architecture v0.5 — controlled execution foundation

## Implemented

A trusted host registers a fixed set of typed tools, each with a risk level,
argument validator, handler and outcome verifier. The execution engine accepts
an explicit Plan and one Action per step. It validates dependencies, arguments,
tool identity and host risk policy before issuing a short-lived, single-use
review. The host must display the complete review (including actual tool names
and arguments) and obtain approval; a model cannot supply that approval.
Denial, expiry, altered review and replay do not execute actions. The default
risk ceiling is zero. Precondition checks repeat immediately before dispatch.
A failed or unverified step halts the plan and marks remaining steps skipped.
No automatic retries or rollback. A failed action may already have side effects.

Two actual local tools are included: text statistics and exclusive creation
of a UTF-8 .txt note within a trusted dedicated workspace. The latter needs
risk ceiling 1, explicit approval, an allowed filename, and verifies contents
after creation. Existing files are never intentionally overwritten. No shell,
arbitrary paths, generated-code execution, or network tool is registered.

The optional AdaptiveCore execution API is model-independent. Existing calls
to handle() cannot dispatch tools. Model replacement does not reset the host's
execution engine, reviews or permissions. The experimental model remains
test-only and disconnected from normal desktop operation.

## Regression gate

The suite contains 69 test methods: 48 previous and 21 execution cases,
including actual text calculation and temporary workspace file creation,
approval denial, replay, expiration, invalid arguments, failed verification,
model swap, and opt-in integration.

Run:
    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Consult the GitHub Actions conclusion for the actual results.

## Boundaries

This is an in-process trusted-host API, not a security sandbox or an
authentication mechanism. Approval is supplied by host code; no end-user
approval UI is connected yet. The tool registry assumes trusted handlers and
a workspace not controlled by adversarial processes. No handler timeout or
cancellation, durable execution journal, crash recovery or transaction rollback
is implemented; results are returned to the caller in memory. A handler can
block, so only bounded trusted tools are registered. Legacy desktop actions
are unchanged, not governed by this new engine. Full desktop migration and
production authorization require further testing. Actual final model
conformance and real checkpoint regression remain separate release gates.
