# JARVIS Adaptive Architecture — v0.1 foundation

The JARVIS-Ai repository owns cognition, memory, planning and the desktop experience.
The separately developed model owns trained language and coding capabilities.
Neither should require the other for unit testing. No network API is required by
the experimental adaptive core.

## Architecture

User / consented context -> perception -> cognitive orchestrator
-> memory retrieval + model adapter -> proposed response or plan
-> policy / approval -> bounded execution -> verified outcome
-> feedback -> validated experience -> future context

The initial code implements only the text/model boundary, explicitly selected
style preferences, local outcome metadata and user feedback. It does not
implement autonomous planning, semantic memory, or learning from inferred behavior.
Feedback counts are not model accuracy and do not modify model weights.

## Design decisions

- Python standard library; no GPU or additional model dependency.
- IntelligenceModel protocol is the contract for our own model adapter.
- No-model mode explicitly reports unavailability. Test doubles are not intelligence.
- Separate SQLite database, e.g. data/adaptive.db, avoids legacy schema migration.
- Do not persist raw input or reply in the new experience store. Legacy chat
  persistence is unchanged; privacy improvements there are a later migration.
- Model output is data, never direct authorization to execute commands.
- Explicit preferences are allowlisted and cannot change permissions.
- No background monitoring, shell execution, or weight updates in this core.

## Development gates

1. Foundation: isolated core, typed interface, preferences, feedback and unit tests.
2. Memory: scoped working/episodic/semantic memory, provenance, deletion and retention.
3. Cognition: structured intent, context fusion, uncertainty, planning and clarification.
4. Execution: typed tool registry, explicit authorization, action-specific confirmation,
   timeout and result validation. Move legacy UI action dispatch behind policy first.
5. Adaptation: evaluate feedback and verified outcomes; test candidate policy changes
   and allow rollback. Keep automatic model-weight training out of the runtime.
6. Integration: implement adapter to the custom model, measure quality and latency;
   connect UI and EventBus after regression tests. Legacy Ollama is not required by
   the new core but remains in the existing desktop path until migration.

## Test

From the repository root, using Python 3.10 or later:

    python -m unittest discover -s tests -p test_adaptive_core.py

The current desktop entry point is intentionally unchanged. This is a development
foundation, not a replacement for the existing application.
