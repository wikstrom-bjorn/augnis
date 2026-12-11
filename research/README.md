# Augnis Research

Start here when taking over the research project. This is the working index, not a results paper.

## Research question

Every model's knowledge is permanently stale relative to what has been published, and retraining only moves the cutoff. The thesis under test is the loop that follows: use the model's knowledge, verify it against a newer source, and store the difference as a durable, cited delta so any model can reuse it without retraining. The world model's job in that loop is propagation — given one verified delta, decide what else is now suspect. Propagation raises doubt; asserting a fact always requires its own verified source. Bisociation and cross-domain mechanism transfer are the original framing and remain unsupported hypotheses, kept separate from this loop.

## Sources of record

- [The Larynx Problem](https://doi.org/10.5281/zenodo.19413234) (doi:10.5281/zenodo.19413234): the published argument this project tests. Its constructive proposal — bisociation and cross-domain mechanism transfer — is the part that has **not** survived a fair control here. Its core premise, that a language model is an expression channel rather than an epistemic authority, is the part that has.
- [Original protocol](PROTOCOL.md): historical post-pilot draft, not a preregistration.
- [Mechanism transfer research design](AGI-GAP.md): current hypothesis, controls, pilot audit and interpretation limits.
- [Historical pilot output](../forecasting_results.json): historical parser output, not raw responses. Do not mix it with new runs.
- [Published test data](data/README.md): synthetic run archives, external benchmark certificates and reproduction instructions.

## External benchmark pilot

The [PrOntoQA-OOD pilot](PRONTOQA-RESULT.md) used 24 official examples. Augnis and a standalone rule engine both certified all 24, versus 2 for each unaided local model. The tie isolates the gain to symbolic execution on this fragment, not a component unique to Augnis. This pilot is separate from the published synthetic experiment artifacts.

## Current milestone

**The supported claim is a discipline, not an architecture.** In the [verified-answer study](VERIFIED-ANSWERS-RESULT.md) a willing local model presented 18 facts and got **0** right, while requiring a complete trace — question, source URL, fetch time, response hash, verified value — brought presented errors to zero at 15 of those 18 as authoritative answers, on half the verifications of checking every question, and kept answering offline. That is the Larynx loop working.

No experiment with a fair control has supported a specific advantage for the *structure*. The [Federal Reserve pilot](FED-EVIDENCE-RESULT.md) tied a standalone date rule, the [PrOntoQA-OOD pilot](PRONTOQA-RESULT.md) tied a standalone rule engine, the pre-registered [partial revision comparison](PARTIAL-REVISION-RESULT.md) tied flat per-field rules at 152/152, and the [cross-container repair](PROPAGATION-V2-RESULT.md) was worse than plain containment. What survives is provenance enforcement, verify-once reuse, durable offline knowledge, and a modest same-container triage signal for what else may be stale. These are engineering results, not a demonstration of general reasoning or AGI.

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
- [x] Pre-register a question type chosen by a rule stated beforehand, piloted on different items, so the loop is tested where a stale belief exists. See the [verified-answer result](VERIFIED-ANSWERS-RESULT.md): the earlier universal abstention was a prompt artifact; with it removed the model committed every time and was wrong every time, and the trace requirement cut presented errors from 15 to 0. The declared gate still records a non-pass, because an equal-coverage condition was violated in the favourable direction and was not re-scoped after the fact.
- [x] Re-run the cost comparison with the verification-count condition phase-scoped, declared in advance, across two models and two question types. See the [replication result](VERIFIED-ANSWERS-V2-RESULT.md): both PyPI cells passed every condition with the models at **0 of 18** and the store at **18 of 18** on half the verifications, but both release-tag cells were destroyed by an exhausted GitHub rate limit, so the declared gate is not met. Across all four cells the store presented zero wrong facts, including where its source had gone dark.
- [ ] Re-run the release-tag cells with authenticated requests and an exhausted-budget precondition checked at freeze.
- [x] Commit prospective forecasts that resolve after the fact. See the [prospective commitment](PROSPECTIVE-COMMITMENT.md): 40 questions locked on 2026-12-11, resolving 2027-01-31 and 2027-03-31, scored mechanically with no adjudicator. The no-evidence arm refused all 40, so the design has collapsed to the model with verified evidence against the historical base rate.
- [ ] Resolve the prospective forecasts after each horizon and publish the scores whatever they are.
- [ ] Open items for a confirmatory study: independent adjudication of answer keys, prospective forecasts with future resolution dates, effect sizes with uncertainty that respect clustering, and replication by someone outside this project.

Run the local tests from the repo root: `python -m unittest discover -s tests -v`.
