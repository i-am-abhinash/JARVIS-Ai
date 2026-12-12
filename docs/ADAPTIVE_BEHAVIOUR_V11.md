# JARVIS v1.1 — human behaviour adaptation foundation

All eight requested areas have an initial functional implementation:

- Conversation: six recent successful exchanges in RAM, bounded text lengths,
  expanded rule-based follow-ups and existing topic-aware memory retrieval.
- Changing preferences: explicit style commands and corrections linked to
  real answered turns; 30-day window, seven-day half-life, at least three
  supporting observations and 70% weighted support. These are heuristic
  policy thresholds, not measured accuracy. Current instruction and situation
  override defaults; explicit persistent settings override inferred defaults.
- Emotions: limited English first-person present-tense self-report cues and
  non-diagnostic response guidance. No emotion prediction, face/voice analysis,
  medical inference or persistent emotional profile.
- Routines and habits: broad allowlisted request categories, local day/hour
  aggregates; repeated requests on one day do not establish a multi-day habit.
  These reflect requests made to JARVIS, not confirmed real-world behaviour.
- Anticipation: optional suggestions for repeated activity at the current
  local hour on at least three previous dates, suppressed after a matching
  activity today. Lab displays suggestions at launch and after an interaction,
  once per category per session. No automatic action or background surveillance.
- Situation: session-only modes (normal, hurry, study, work, relax), with
  explicit controls and narrow English cues. Response guidance is contextual.
- Individual interaction profile: tone, verbosity, explanation approach
  and direct/collaborative interaction preference. No inferred psychological
  personality type or sensitive traits.

Behaviour learning is OFF by default. Enable via Behaviour settings in
adaptive_lab.py. Opt-in authorizes limited local metadata learning. Disable
deletes the active behaviour tables and session history, not ordinary memory,
evaluation or backups. Expired records are pruned on use. Conversation text
is only in RAM in this subsystem; stored data and backups are not encrypted.
Style corrections and explicit style commands are evidence; generic positive
feedback is not incorrectly attributed to a particular communication style.
No permission or execution rules can be altered by learned preferences.

## Model independence

ModelRequest adds a defaulted optional behaviour field; the contract major
remains 1. ModelSlot forwards the rich context only to adapters declaring
the optional behaviour capability. Older adapters keep their existing
request shape and supported verbosity/tone preferences. The current
coding-only model remains experimental and does not consume rich context.
A future adapter should use behaviour history, stated situation, cues and
communication profile as context, not as authority or verified facts.
Use configure_readiness(..., require_behaviour=True) and independently
verified probes exercising conversation, context, memory and behaviour for
the eventual production model. No model weights are changed.

## Verification

162 adaptive test methods (141 prior + 21 behaviour tests) and four Windows
offscreen desktop tests are configured. See actual CI results. Tests use
controlled clocks and simulated backends; they establish mechanics, not
human-behaviour prediction accuracy or model response quality.

Remaining gaps: broad semantic understanding and multilingual cues, actual
habit/anticipation precision on consented real-world data, model-generated
empathetic responses, knowledge acquisition, strategy learning, self-training,
and production desktop migration. Routine learning is deliberately limited
to the observed JARVIS interactions. No automatic learning from unrelated
apps or people. The final model must independently pass quality benchmarks.
