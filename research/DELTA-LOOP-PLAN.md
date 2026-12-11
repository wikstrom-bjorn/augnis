# The Larynx loop with live verification

**What this finally tests.** Every model's knowledge is stale relative to what has been published, and retraining only moves the cutoff. The thesis is that a verified difference should be fetched once and stored, so that any model afterwards has newer local knowledge without retraining. The three earlier studies all handed every arm the same prepared evidence, so none of them tested this. Here the model answers from its own weights, the verification is a real network call to a live source, and only the difference is kept.

**Question type and live source.** The latest released version of a Python package on PyPI, which changes often enough that a fixed model is reliably behind. The live source is `https://pypi.org/pypi/<package>/json`, fetched during the run. A sealed snapshot of the same values is taken at freeze time and used only for scoring; any disagreement between a live fetch and the snapshot is recorded as source drift rather than silently resolved.

**Two phases.** An online series of 24 questions over 12 packages, each asked twice in a fixed shuffled order, then an offline series of 12 questions where the network is denied: 8 packages from the online phase and 4 that were never seen. Every arm starts with an empty store. The offline phase is where the thesis makes its real claim — durable local knowledge, available with no network.

| Arm | Policy |
|---|---|
| `model_only` | ask the model, never verify |
| `verify_always` | ask the model, then fetch on every question |
| `plain_cache` | no model; answer from the store, fetch on a miss |
| `delta_loop` | answer from the store when present; otherwise ask the model, fetch, store the verified value with its source |

**Store discipline.** Only a verified value and the URL that established it may be stored; a model claim is kept alongside as the recorded difference but is never answerable. An attempt to overwrite an existing record with a different value without re-verification raises instead of silently updating, so one bad fetch cannot rewrite settled knowledge.

**Strict contract.** Model output must be JSON with exactly one key `version`: a version string, or `null` for an explicit "I do not know". Prose, bare numbers and duplicate keys count as invalid, and invalid is reported separately from abstention and from a wrong answer.

**Double lock.** Lock A holds the question series, prompt, options, model digest, Ollama version, arm list, gate and the SHA-256 of both source files. Lock B is the sealed truth snapshot, present in Lock A only as a digest; `run` refuses to proceed if it no longer matches. Both are pushed to the public remote before the run.

**Gate and declared falsification condition.** Online: `delta_loop` must match `verify_always` on correct answers while using strictly fewer fetches. Offline: `delta_loop` must beat `model_only` and be at least equal to `plain_cache` on correct answers. No stored record may disagree with the sealed truth. Anything else is a negative result.

**Stated in advance, so it cannot be claimed afterwards.** A plain cache attains the same online numbers by construction — this design cannot show that the loop retrieves better than caching, and we will not present it as if it did. What the loop can show is a combination no single baseline has: correct answers for verified items with the network gone, plus an answer at all for items never fetched. If `delta_loop` merely ties `plain_cache` everywhere, the honest conclusion is that the model contributes nothing beyond being a fallback, and the loop is a cache with provenance.

**Known limits.** One question type, 16 packages, one local model, one source. Version strings are an easy case: short, exact, and unambiguous to verify. Nothing here measures whether the loop helps on claims that need judgement to verify, and the offline phase is a controlled denial rather than a real deployment. A pass justifies a larger pre-registered study with several question types and models, not a general claim.
