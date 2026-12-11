# Augnis Research

Start here when taking over the research project. This is the working index, not a results paper.

## Research question

Every model's knowledge is permanently stale relative to what has been published, and retraining only moves the cutoff. The thesis under test is the loop that follows: use the model's knowledge, verify it against a newer source, and store the difference as a durable, cited delta so any model can reuse it without retraining. The world model's job in that loop is propagation — given one verified delta, decide what else is now suspect. Propagation raises doubt; asserting a fact always requires its own verified source. Bisociation and cross-domain mechanism transfer are the original framing and remain unsupported hypotheses, kept separate from this loop.

## Sources of record

- [Original protocol](PROTOCOL.md): historical post-pilot draft, not a preregistration.
- [Mechanism transfer research design](AGI-GAP.md): current hypothesis, controls, pilot audit and interpretation limits.
- [Historical pilot output](../forecasting_results.json): historical parser output, not raw responses. Do not mix it with new runs.
- [Published test data](data/README.md): synthetic run archives, external benchmark certificates and reproduction instructions.

## External benchmark pilot

The [PrOntoQA-OOD pilot](PRONTOQA-RESULT.md) used 24 official examples. Augnis and a standalone rule engine both certified all 24, versus 2 for each unaided local model. The tie isolates the gain to symbolic execution on this fragment, not a component unique to Augnis. This pilot is separate from the published synthetic experiment artifacts.

## Current milestone

**No experiment with a fair control has yet supported a specific advantage for the structured catalogue.** The [Federal Reserve pilot](FED-EVIDENCE-RESULT.md) tied a standalone date/scope rule, the [PrOntoQA-OOD pilot](PRONTOQA-RESULT.md) tied a standalone rule engine, and the pre-registered [partial revision comparison](PARTIAL-REVISION-RESULT.md) tied flat per-field temporal rules at 152/152 with both outputs equally guarded. Under the condition published before that run, the supported claim is narrowed: Augnis protects canonical values and provenance from model rewriting, and symbolic execution beats unaided local models on these tasks, but neither result requires a typed, versioned knowledge graph. The next milestone is therefore a decision about scope rather than another variant of the same comparison. These are engineering results, not a demonstration of general reasoning or AGI.

## Gates before a confirmatory run

- [x] Reproduce the historical parsing failure and document what the pilot can and cannot show.
- [x] Integrate the strict forecast contract in a local development runner. It records exact prompts, raw model responses, parse status and configuration and reports matched Brier and coverage separately.
- [x] Run a local wiring check with independently computed outcomes and correct versus deliberately wrong hand-authored mappings over the same facts. See [development run 01](TRANSFER-SMOKE.md).
- [x] Run a separate, locally locked reserve split by mechanism family. The [reserve v1 result](TRANSFER-RESERVE-RESULT.md) did **not** meet the [prospective gate](TRANSFER-RESERVE-PLAN.md). This lock is not an external preregistration.
- [x] Compare exact execution of explicitly mapped rules with prompt-only computation on a fresh reserve. See the [execution result](TRANSFER-EXECUTION-RESULT.md): the gate was met, with hand-authored rules and mappings.
- [x] Hide role assignments and test exact graph matching against text-only and shuffled controls with the same executor. See the [hidden mapping result](TRANSFER-MAPPING-RESULT.md): the gate was met on constructed typed graphs.
- [x] Run a synthetic comparison of [evidence-gated revision](EVIDENCE-REVISION.md) against frozen, uncritical-update and text-only arms. The [revision result](REVISION-TEST-RESULT.md) met the local engineering gate; real source validation has not been tested.
- [x] Test new deductions from independent synthetic premises and cross-model catalog consumption. See the [composition result](COMPOSITION-RESULT.md): composition passed; handoff fidelity depended on the model.
- [x] Return the authoritative result and provenance programmatically, then test cross-model explanation fidelity on a new reserve. See the [handoff result](HANDOFF-RESULT.md): field protection held for both models, with no numerical gain over direct regeneration.
- [x] Test real, time-stamped sources where the answer depends on the date. See the [Federal Reserve result](FED-EVIDENCE-RESULT.md).
- [x] Pre-register and run a partial-revision comparison with both arms equally guarded. See the [partial revision result](PARTIAL-REVISION-RESULT.md).
- [x] Test whether one verified delta predicts what else went stale, against flag-nothing, flag-everything and keyword baselines under a double lock. See the [propagation result](PROPAGATION-RESULT.md): typed structure led on micro F1 but missed a cross-container cohort, so the declared gate was not met.
- [x] Re-run propagation with pre-declared relation types that cross container boundaries on a disjoint corpus. See the [cross-container result](PROPAGATION-V2-RESULT.md): the repair was strictly worse than plain containment, the earlier blind spot proved corpus-specific, and the declared stopping rule now applies — no further relation types are added to this design.
- [x] Build the missing step of the loop: verify against a live source and store the delta, measuring network calls and offline capability. See the [delta loop result](DELTA-LOOP-RESULT.md): every gate condition passed, but the model abstained on all 88 calls, so no delta existed and the run measured a cache with provenance. The protocol said in advance that such a pass carries no weight.
- [ ] Pre-register a question type chosen by a rule stated beforehand — claims the model commits to without abstaining, piloted on different items — so the loop can be tested where a stale belief actually exists.
- [ ] Open items for a confirmatory study: independent adjudication of answer keys, prospective forecasts with future resolution dates, effect sizes with uncertainty that respect clustering, and replication by someone outside this project.

Run the local tests from the repo root: `python -m unittest discover -s tests -v`.
