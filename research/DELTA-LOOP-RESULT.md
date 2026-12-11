# Live-verification delta loop: result

**The gate passed, and the result is nevertheless hollow.** Every pre-registered condition was met, but the model answered `{"version": null}` on **all 88 calls**. It never made a claim, so no difference between model belief and verified reality was ever recorded. The store filled with verified values whose `model_claim` is `null`. By the caveat written into the protocol before the run, the honest conclusion is that this run measured a cache with provenance, and the measuring instrument — not the hypothesis — is what failed.

## Result

[Pre-registered protocol](DELTA-LOOP-PLAN.md), both locks pushed as `249997cf37d5a28923f3328c774b60929b6b875f` before the run. 24 online questions over 12 PyPI packages, then 12 offline questions with the network denied, of which 4 packages were never seen. Live source `https://pypi.org/pypi/<package>/json`; no source drift against the sealed snapshot.

| Arm | Online correct /24 | Online fetches | Offline correct /12 | Offline abstained | Offline unavailable | Offline fetches |
|---|---:|---:|---:|---:|---:|---:|
| `model_only` | 0 | 0 | 0 | 12 | 0 | 0 |
| `verify_always` | 24 | 24 | 0 | 0 | 12 | 0 |
| `plain_cache` | 24 | 12 | 8 | 4 | 0 | 0 |
| `delta_loop` | 24 | **12** | **8** | 4 | 0 | **0** |

Gate: online accuracy equal to `verify_always` — yes. Strictly fewer online fetches — yes, 12 against 24. Offline better than `model_only` — yes. Offline at least `plain_cache` — yes, as an exact tie. No stored record disagreeing with the sealed truth — yes, zero.

## What actually happened

With a strict one-key contract and an explicit instruction not to guess, Twil 8B abstained on **100 %** of questions, online and offline, seen and unseen. That is worth recording in its own right: the overconfidence this project originally set out to correct did not appear at all under a strict contract and an explicit permission to say "I do not know". Zero wrong answers and zero invalid outputs in 88 calls.

But it also means the thesis was not tested. The loop's premise is that the model holds a stale belief which verification corrects and the store preserves. With no belief, there is no delta. Everything `delta_loop` did, `plain_cache` did identically with no model at all, and the only difference offline was that the loop returned an abstention for the four unseen packages while the cache returned a miss — a difference in wording, not in capability.

The one real finding that survives is about cost structure, and it is not about models: verifying every question cost twice the network calls for the same accuracy, and a store removed the network from the repeat questions entirely. That is caching, correctly measured.

## Why the question type was wrong

Package versions are exact, short, and the kind of fact a model knows it cannot know. They make an ideal verification target and a useless elicitation target. A real test of the loop needs claims the model will actually commit to — the sort of thing it answers fluently from training data and gets wrong because the world moved. That is a different question type, and choosing it after seeing this run would be tuning, so the next study must declare it in advance.

The honest next step is therefore **not** to re-run this design with a looser prompt until the model talks. It is to pre-register a question type selected by a rule stated beforehand — for example, claims the model answers without abstention in a pilot on *different* items — and to keep this run on record as the reason.

## Limits

One question type, 16 packages, one 8B model, one source, one controlled offline denial. The gate was designed to be winnable by a cache and said so in advance; the pass carries no weight as support for the thesis. The abstention finding is specific to this contract and prompt and does not generalise to other phrasings, let alone other models.

## Audit and reproduction

- Published artifacts: [`data/delta-loop-v1/`](data/delta-loop-v1/) — `lock.json`, `sealed-truth.json`, `attempts.jsonl`, `raw-model-responses.json`, `analysis.json`. All 88 raw model responses are included.
- Lock A SHA-256: `41c11168e4345a4940c4642379d560f5f22019f68337d855dfd002de28f59783`; sealed truth SHA-256: `30e1a6743feaf48f70072641fcc0f2288d8160c542498a844469a202003cabe3`. Both were public before `attempts.jsonl` existed.
- Recompute without re-running: `python -m benchmarks.run_delta_loop score --dir research/data/delta-loop-v1`. Live versions will move on, so a full re-run compares against a new snapshot rather than this one.
