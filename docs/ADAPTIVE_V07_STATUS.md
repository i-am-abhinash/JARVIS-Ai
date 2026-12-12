# Adaptive architecture v0.7 — self-evaluation foundation

The optional evaluation layer records scoped outcome metadata from the
cognitive core and controlled execution. It separates response availability
(answered / non-clarification requests), user feedback acceptance
(accepted / rated answers), and verified execution (verified / attempted
plans excluding denial, expiry and invalid reviews). None is general model
accuracy. Empty denominators return no rate. Reports use a bounded recent
event window; different metrics may have different denominators.

Recurring errors, unavailable models, low acceptance and low verification
produce conservative diagnostic recommendations, not autonomous fixes.
Matched externally verified benchmark cases can be compared for baseline
and candidate pass rates, improvements and regressions. Case truth comes
from trusted external evaluation, not model self-assessment.

Successful replies carry model version metadata. Version-filtered feedback
can be compared descriptively; version-specific availability is suppressed
because errors cannot reliably be attributed to a version yet. Model
replacement preserves evaluation history. No raw prompts, tool arguments
or model outputs are stored by this subsystem. Scope is a trusted host
partition, not authentication. Explicit scope deletion is supported.

Telemetry failures increment an in-memory counter and do not retry an
already executed action or change a successful answer into a failure.
The optional core record_feedback API updates evaluation and legacy
feedback separately; it is not an atomic distributed transaction.
Evaluation events do not constitute a durable execution journal.

## Regression gate

101 tests: 84 previous, 17 self-evaluation tests. The suite covers empty
and mixed outcomes, deduplication, scope isolation, feedback revision,
benchmark comparability, model replacement, real text tool verification
and telemetry failures.

    python -m unittest discover -s tests -p "test_adaptive_*.py" -v

Check actual hosted CI conclusions before claiming a pass. The experimental
coding model is still test-only; real checkpoint inference and final
model conformance require separate testing. No autonomous correctness
judge, policy optimizer, weight updates, full desktop migration or
general intelligence accuracy claim is introduced here.
