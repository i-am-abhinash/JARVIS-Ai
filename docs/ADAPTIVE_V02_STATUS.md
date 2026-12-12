# Adaptive architecture v0.2 — memory foundation

Implemented local SQLite fact and experience storage, explicit consent for writes,
scope-key isolation, update, deletion, optional expiry, deterministic keyword
retrieval, and optional memory injection into the existing ModelRequest interface.
No implicit writes from user prompts or model output. Existing callers without
memory remain supported. The normal desktop application is unchanged.

## Verification

Local Linux, Python 3.13.5: 14/14 unittest cases passed (five previous core tests,
six memory tests, three integration tests). The tested core, memory, and test
source Git blob hashes match the committed source. Real V0.4 unified model smoke
test used CPU PyTorch 2.10.0, with the checkpoint manifest verified: two GCD
candidate generations (Python and C), invalid plain-text input rejected, feedback
counts recorded. Generated code was not executed or evaluated for correctness.

Repeat from the repository root:

    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

The adaptive-regression GitHub Actions workflow is configured to run on pushes
and pull requests on Linux and Windows, with Python 3.10 and 3.12. Its hosted
results are not claimed until observed. Real model tests require the separately
distributed model package; use the manual runner described in
EXPERIMENTAL_MODEL_TESTING.md.

## Remaining limits

Keyword search is not semantic retrieval; the experimental coding adapter does
not consume recalled memories. Scope is a caller-provided partition, not an
authentication boundary. Storage is not encrypted; logical deletion is not
secure erasure. Expiry is filtered and purged when a scope is recalled.
No raw prompts are automatically saved, but explicitly remembered values are
stored as text. Source labels are provenance metadata, not independent proof.
No working conversational memory, autonomous learning, model weight changes,
desktop integration, full legacy regression, or Windows validation yet.

Keep the new core isolated until the regression gate passes and the integration
policy is reviewed. Do not use the test model in production.
