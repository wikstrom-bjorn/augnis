# Verified answers only: study result

**The model presented 18 facts and got 0 right.** Asked for the latest GitHub release tag of six well-known repositories, `phi3:14b` committed to an answer every time it was asked and was wrong every time it could be checked. The trace-enforcing policy presented 15 facts, **all 15 correct**, using half the verifications of verifying on every question, and kept answering correctly with the network gone. The pre-registered gate nevertheless records **not passed**, for a reason given below that I am not going to rewrite after the fact.

## Result

[Pre-registered protocol](VERIFIED-ANSWERS-PLAN.md); pilot lock public as `e7eaf00b9f33b2c2ac2cd793f99e7530081ea417`, study lock and sealed truth as `8f5885f66326e59cdde0a34b26f10bfa4f85f01c`, both before any study inference. Model and question type were chosen by the locked selection rule from the pilot, not by preference. 21 questions per policy: 14 online over 7 items, then 7 offline with the network denied.

| Policy | Presented as fact | Correct | Wrong | Unsupported by any source | Labelled unverified | No answer | Verifications |
|---|---:|---:|---:|---:|---:|---:|---:|
| `model_only` | 18 | **0** | 15 | 3 | 0 | 3 | 0 |
| `abstain_only` | 0 | 0 | 0 | 0 | 0 | 21 | 0 |
| `verify_every_answer` | 10 | 10 | 0 | 0 | 8 | 3 | 10 |
| `verified_store` | **15** | **15** | 0 | 0 | 3 | 3 | **5** |

Online only, where the cost comparison is apples to apples: `verified_store` and `verify_every_answer` both presented 10 facts, both correct, on **5 verifications against 10**. Offline, `verified_store` presented 5 correct facts from its store while `verify_every_answer` could present none.

## The pilot, and what it overturned

The [previous run](DELTA-LOOP-RESULT.md) concluded that the model would not commit. That was wrong, and the fault was mine: the earlier prompt told the model not to guess. With that sentence removed, commit rates were 1.0 for `phi3:14b` and `twil-8b-balanced` on PyPI versions, 1.0 for `phi3:14b` on release tags, and 0.2 for `twil-8b-balanced` on tags. The selection rule picked `phi3:14b` with release tags at a commit rate of 1.0. **The universal abstention was a prompt artifact, not a property of the models** — a reminder that a null result can be an instrument failure, and that publishing it is what made the correction possible.

## Why the gate says "not passed"

Four of five conditions held: zero wrong facts, more coverage than pure abstention, fewer verifications than verifying everything, and `model_only` presenting at least one wrong fact so the set did exercise staleness. The failing condition was *equal coverage to* `verify_every_answer` — and it failed because `verified_store` covered **more**, 15 against 10, since its store still answers offline.

That equality was written as a fairness guard so a cheaper policy could not win by answering less. Scoped to the online phase, which is what it was about, coverage is exactly equal at 10 and the verification count is halved. Scoped to the whole run, it is violated in the favourable direction. The condition was mis-specified by me, and pre-registration means reporting that as a non-pass with the explanation rather than quietly re-scoping the metric. The next study in this line will phase-scope the cost comparison, declared in advance.

## What this does and does not show

It shows, on real sources with every claim checked: a model that is fully willing to answer can be **completely wrong** on a question type it answers fluently, and a trace requirement reduced presented errors from 15 to 0. Zero is partly by construction — nothing without a complete trace may be presented — so the informative numbers are the others. Coverage cost was modest: 15 authoritative facts against 18 claims that happened to be worthless. Verification cost halved against verifying everything, at identical online coverage. And durable local knowledge is real: five correct facts answered offline, each with its source URL, fetch time and response hash.

It does not show that the store improves retrieval or that a knowledge graph contributes anything; the store here is a keyed table with provenance. It does not generalise beyond one model, one question type, one source and 21 questions, and release tags are an unusually unforgiving target — `sqlalchemy/sqlalchemy` tags releases as `rel_2_1_10`, a format no model would produce from habit. A fairer reading is that this measures the *discipline*, not the model and not the structure.

## Audit and reproduction

- Published artifacts: [`data/verified-answers-v1/`](data/verified-answers-v1/) — pilot lock, attempts, raw responses and analysis; study lock, sealed truth, attempts, all 53 raw model responses, the stored traces and the analysis.
- Study lock SHA-256: `40f24591adb291c28106bf6ee0f7ac335e8a363038dff8c35479ed9ab7b32f52`; sealed truth SHA-256: `a8279a8d5006a78addf305000f77941c24a53e071fe959493a67647e161377a9`.
- One amendment was made after the pilot and before the study, and is recorded in the protocol: a second locked item, `django/django`, publishes no GitHub release, so the harness accepts more than one unverifiable item. No locked item was substituted or removed.
- Recompute without re-running: `python -m benchmarks.run_verified_answers score --dir research/data/verified-answers-v1`. Release tags move, so a full re-run compares against a new snapshot.
