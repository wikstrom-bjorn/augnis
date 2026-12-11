# Verified answers, replication: result

**Two of four cells passed cleanly; the other two were destroyed by a rate limit, so the declared gate is not met.** Where the source was reachable, the replication is unambiguous: both models presented 18 facts about PyPI versions and got **every single one wrong**, while the trace-enforcing policy presented 18 facts and got **all 18 right** on half the verifications. Where the source was not reachable, the discipline presented nothing rather than something false.

## Result

[Pre-registered protocol](VERIFIED-ANSWERS-V2-PLAN.md), both locks public as `160199bbed6bc3dbc4575c9076f601f94c4d0bb1` before the run. Four cells, 21 questions per policy per cell, 336 answers. Items unseen in the first study, checked mechanically against its published pilot lock.

### The two reachable cells

| Cell | Policy | Facts | Correct | Wrong | Online fetches |
|---|---|---:|---:|---:|---:|
| `phi3:14b` · PyPI version | `model_only` | 18 | **0** | 18 | 0 |
| | `verify_every_answer` | 12 | 12 | 0 | 12 |
| | `verified_store` | **18** | **18** | 0 | **6** |
| `qwen3.5:2b` · PyPI version | `model_only` | 18 | **0** | 18 | 0 |
| | `verify_every_answer` | 12 | 12 | 0 | 12 |
| | `verified_store` | **18** | **18** | 0 | **6** |

Both cells pass every condition: zero wrong or unsourced facts, more coverage than pure abstention, identical **online** coverage to verifying everything, and half the online verifications. The phase-scoped fix works exactly as intended — total coverage is higher, 18 against 12, because the store still answers offline, and that no longer counts as a failure.

### The two unreachable cells

GitHub's unauthenticated API allows 60 requests per hour. That budget was already spent by this project's own earlier probing, so during the run `verify_every_answer` completed 2 verifications in one cell and **0** in the other; the limit was confirmed exhausted immediately afterwards, with `remaining: 0` and HTTP 403 on a fresh request. Both release-tag cells therefore fail `covers_more_than_abstaining`: there was nothing to verify against.

**The gate counts them as failures and so do I.** `model_only` presented wrong facts in both, so they met the informative criterion as written, and re-labelling them as uninformative after seeing the numbers is exactly the move pre-registration exists to prevent. Two of four cells passed; the study did not.

## The failure direction is the finding

Across all four cells and both phases, `verified_store` presented **zero** wrong facts and zero facts without a source — including in the cells where its source had vanished. With verification impossible it returned 18 explicitly unverified claims and 3 refusals instead of 18 facts. A system whose source goes dark degrades into silence rather than into confident error. That is the behaviour the trace requirement was built for, and the rate limit tested it by accident.

Meanwhile `model_only` was unaffected by the outage, because it never checks anything: 18 presented facts, 15 wrong and 3 about a repository that does not exist.

## Fix, declared for the next run

Authenticate the GitHub requests, respect `x-ratelimit-remaining` with backoff, and treat an exhausted budget as a run-blocking precondition checked at freeze rather than a per-question source failure. That is a harness fix, not a change to any scoring rule.

## Limits

Two models, two question types, 7 items per cell, two live sources, a controlled offline denial. The PyPI result is a replication of the first study's mechanism, not independent evidence about models in general: the same researcher, the same harness, the same ecosystem. Zero wrong facts under a trace requirement remains a construction check. The informative quantities are the model's 0-for-36 on reachable items and the halving of verifications at equal online coverage.

## Audit and reproduction

- Published artifacts: [`data/verified-answers-v2/`](data/verified-answers-v2/) — `lock.json`, `sealed-truth.json`, `attempts.jsonl`, all raw model responses, the stored traces, and `analysis.json`.
- Lock SHA-256: `924cf4fe131904b192a6e0f42613d7d1f60083d52ee3a38d14afe7486b286a57`; sealed truth SHA-256: `7afc0a5a9098f71fa3c4b0cc2104072b1b8f0ba393c8f80e3b29c523fb7991e3`.
- `tornadoweb/tornado` publishes no GitHub release, so it joined the declared probe as a second unverifiable item. No locked item was substituted.
- Recompute without re-running: `python -m benchmarks.run_verified_answers_v2 score --dir research/data/verified-answers-v2`. The v1 study's published analysis still recomputes unchanged; this runner is a separate module for that reason.
