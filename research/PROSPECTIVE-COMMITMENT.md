# Prospective forecasts: commitment, not yet a result

**Nothing is resolved. That is the point.** Forty binary forecasts were elicited and locked on 2026-12-11, before any of their outcomes exist. The earliest resolution date is 2027-01-31 and the latest 2027-03-31. `resolve` currently reports **0 resolved, 40 pending** and refuses to score an unresolved question. This file records the commitment so the numbers cannot move later.

[Pre-registered protocol](PROSPECTIVE-PLAN.md), published as `160199bbed6bc3dbc4575c9076f601f94c4d0bb1` before elicitation.

## What is locked

| | |
|---|---|
| Questions | 40 — twenty PyPI packages, each asked at both horizons |
| Horizons | `2027-01-31` (51 days) and `2027-03-31` (110 days) |
| Resolution | mechanical: a matching upload date in the live PyPI history, with source URL and response hash recorded; no model and no human adjudicator |
| Forecasts file | `forecasts.jsonl`, SHA-256 `2d852f24d3919aa6261e01b2e7bbf71d9edaf3ac26a8e9b40505b3a3a1b44d27` |
| Model | `phi3:14b`, temperature 0, seed 17 |

## One arm came out empty, and it is reported now rather than later

| Arm | Usable forecasts | Mean | Range | Distinct values |
|---|---:|---:|---|---:|
| `base_rate` | 40 / 40 | 0.716 | 0.17 – 0.99 | 19 |
| `model_only` | **0 / 40** | — | — | — |
| `model_with_evidence` | 40 / 40 | — | 0.21 – 0.99 | 20+ |

Asked the question with no evidence, the model returned `{"probability": null}` on **all forty** questions. Given the verified release history it committed to a probability every time, and the probabilities vary rather than sitting on a constant.

Unlike the [earlier null result](DELTA-LOOP-RESULT.md), this refusal is not obviously a prompt artifact: a release-cadence question genuinely cannot be answered from training data, and declining is defensible. But the consequence is the same — **the three-arm design has collapsed to two.** The comparison that remains is `model_with_evidence` against `base_rate`, which was always the hard and interesting baseline. The no-evidence arm will be reported as refused, not imputed, and not replaced with 0.5.

That also means one hypothesis this study could have tested is now untestable here: whether evidence improves a forecast the model would otherwise have made. It cannot, because there is no such forecast.

## What would count as support, unchanged from the protocol

`model_with_evidence` reaching a lower mean Brier than `base_rate` on resolved questions, with non-constant probabilities and a reported outcome balance that does not by itself explain the gap. A lower Brier alone does not establish better calibration. The two horizons share packages and are clustered, so the numbers will be descriptive.

The base rates average 0.716, so most questions are expected to resolve YES. An arm that simply forecasts high will look good. **The outcome balance must be read before the scores**, and if it is heavily one-sided the comparison is weak regardless of what the Brier difference says.

## Audit

- Published artifacts: [`data/prospective-v1/`](data/prospective-v1/) — `lock.json` with questions, base rates and release histories; `forecasts.jsonl`; all 80 raw model responses with their exact prompts; `commitment.json` with the hashes; `resolution.json` listing the 40 pending questions.
- Lock SHA-256: `de35529cbfe838370e8645130be318e89434a3f0c8d3b7fc7c95a0e445601410`.
- Resolve after a horizon has passed: `python -m benchmarks.run_prospective resolve --dir research/data/prospective-v1`. It verifies the forecast and lock hashes first, reads only the live source, and refuses any question whose end date is still ahead.
