# Prospective forecasts, resolving after the fact

**Why this exists.** Every forecast in this project so far has been retrospective. The model may have seen the outcome in training, and the question set was chosen by someone who already knew what happened. No amount of locking fixes that. This study commits probabilities **before** the outcomes exist, so the only thing that can resolve them is time.

**Questions.** Forty binary questions: for each of twenty Python packages, will it publish at least one new release on PyPI between the freeze date and `2027-01-31`, and the same for `2027-03-31`. Both horizons are asked for every package, so each package contributes a short-window and a long-window question.

**Resolution is mechanical.** A question resolves YES if the live PyPI release history shows an upload dated inside the window, otherwise NO. Resolution reads the source and runs no model, records the matching upload dates, the source URL and a hash of the source response, and refuses to run before the end date has passed in UTC. **No human adjudicates anything.**

**Three arms, locked together.**

| Arm | Where its probability comes from |
|---|---|
| `base_rate` | share of equal-length past windows that contained a release, computed from the package's own upload history before the freeze date |
| `model_only` | the model is asked the question with no evidence |
| `model_with_evidence` | the same model, same question, plus a verified evidence line: release count in the last year, latest release date, current version, and the computed base rate, with its source and retrieval time |

`base_rate` is the baseline that matters. Beating a model with no information proves nothing; beating the package's own historical frequency is the real test, and it is a hard baseline for exactly the reason that makes it honest.

**Contract.** JSON with one key `probability`, a number in [0, 1], or `null` to refuse. Strings, booleans, out-of-range numbers and duplicate keys are invalid, and invalid forecasts are counted and reported — never silently dropped or replaced with 0.5.

**Scoring, declared now.** Mean Brier per arm over resolved questions only, with probabilities clamped to [0.01, 0.99] so no arm can claim certainty. Reported alongside: number resolved, number unusable, mean forecast, and the yes/no balance of outcomes. **A lower mean Brier alone does not establish better calibration** — an arm can win by shading every forecast toward the base rate of the outcome mix. The two horizons share packages and are clustered, so the numbers are descriptive. An arm whose probabilities are effectively constant is reported as uninformative regardless of its score.

**What would count as support.** `model_with_evidence` reaching a lower mean Brier than both `model_only` and `base_rate`, on resolved questions, with non-constant probabilities and a reported outcome balance that does not by itself explain the gap. Anything else is a negative or inconclusive result. The forecasts and their hash are published at elicitation, so no probability can move afterwards.

**Known limits.** One model, one ecosystem, forty clustered questions, and two horizons a few months out. Release cadence is a mild forecasting target compared with the questions this project originally gestured at. This study tests whether verified evidence improves a fixed model's calibration on a resolvable question — nothing broader.
