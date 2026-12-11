# Augnis Research

Start here when taking over the research project. This is the working index, not a results paper.

## Research question

Can an explicit, revisable world model help a fixed language model transfer a mechanism across domains? Bisociation proposes a relation to transfer, prediction exposes it to a test, and the world model is revised when evidence contradicts it. AGI is the motivating question, not the outcome measure.

## Sources of record

- [Original protocol](PROTOCOL.md): historical post-pilot draft, not a preregistration.
- [Mechanism transfer research design](AGI-GAP.md): current hypothesis, controls, pilot audit and interpretation limits.
- [Historical pilot output](../forecasting_results.json): historical parser output, not raw responses. Do not mix it with new runs.
- [Published synthetic test data](data/README.md): locked inputs, raw answers, summaries and reproduction commands for the five completed runs.

## Current milestone

**The synthetic revision test is complete.** The next milestone is a locked study of new deductions from independent premises, followed by a second local model using the same persisted catalog without the original chat. Independent verification against real sources remains a separate validation step. The completed experiments are engineering evidence, not a demonstration of general reasoning or AGI.

## Gates before a confirmatory run

- [x] Reproduce the historical parsing failure and document what the pilot can and cannot show.
- [x] Integrate the strict forecast contract in a local development runner. It records exact prompts, raw model responses, parse status and configuration and reports matched Brier and coverage separately.
- [x] Run a local wiring check with independently computed outcomes and correct versus deliberately wrong hand-authored mappings over the same facts. See [development run 01](TRANSFER-SMOKE.md).
- [x] Run a separate, locally locked reserve split by mechanism family. The [reserve v1 result](TRANSFER-RESERVE-RESULT.md) did **not** meet the [prospective gate](TRANSFER-RESERVE-PLAN.md). This lock is not an external preregistration.
- [x] Compare exact execution of explicitly mapped rules with prompt-only computation on a fresh reserve. See the [execution result](TRANSFER-EXECUTION-RESULT.md): the gate was met, with hand-authored rules and mappings.
- [x] Hide role assignments and test exact graph matching against text-only and shuffled controls with the same executor. See the [hidden mapping result](TRANSFER-MAPPING-RESULT.md): the gate was met on constructed typed graphs.
- [x] Run a synthetic comparison of [evidence-gated revision](EVIDENCE-REVISION.md) against frozen, uncritical-update and text-only arms. The [revision result](REVISION-TEST-RESULT.md) met the local engineering gate; real source validation has not been tested.
- [ ] Test novel deductions from independently verified premises and portability between models using the same catalog.

Run the local tests from the repo root: `python -m unittest discover -s tests -v`.
