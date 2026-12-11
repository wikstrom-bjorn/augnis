# Cross-container propagation result

**The repair failed, and it failed informatively.** Adding the two cross-container relations made the engine strictly worse than plain containment: micro F1 **0.604** against **0.744**, with the same 16 correct flags but 11 false flags instead of 1. The declared gate is not met on either condition. On this unseen corpus, the relation hypothesis derived from the first study's blind spot bought nothing and cost precision.

## Result

[Pre-registered protocol](PROPAGATION-V2-PLAN.md), both locks pushed as `aa50d31918a8bb4a4913e0589b60d3d4c0ef0e95` before the run. Module set `set-b`, disjoint from the first study: 1445 universe members, **zero** overlap with the first universe, 3 cohorts, 10 trials, 50 engine answers.

| Engine | Precision | Recall | Micro F1 | Correct | False flags | Missed |
|---|---:|---:|---:|---:|---:|---:|
| Flag nothing | 0 | 0 | 0 | 0 | 0 | 26 |
| Flag everything | 0.002 | 1.00 | 0.004 | 26 | 14 414 | 0 |
| Docstring keywords | 0.013 | 0.615 | 0.025 | 16 | 1 224 | 10 |
| Containment plus crossing relations | 0.593 | 0.615 | 0.604 | 16 | 11 | 10 |
| **Containment only** | 0.941 | 0.615 | **0.744** | 16 | 1 | 10 |

Gate checks: higher micro F1 than every other engine — **no**. No cohort recall below keywords — **no**.

## Why it failed

Every cohort in this corpus is contained: `plistlib.load/loads/dump/dumps` gained `aware_datetime` in 3.13, the four `getpass` functions gained `echo_char` in 3.14, and two `codecs.StreamReaderWriter` methods gained `keepends` in 3.13. There was no cross-module propagation to recover, so `same_leaf` and `shared_operation` could only add noise — and they did, in the `aware_datetime` and `keepends` cohorts.

That is the finding that matters: **the cross-module blind spot of the first study was corpus-specific, not a general gap.** We generalised from a single failing cohort — `traceback.format_exception_only` and its identically named method — and the repair did not transfer to a corpus we had not seen. This is exactly what pre-registering on a disjoint universe is for; without it we would have reported a fix for a problem that mostly was not there.

Two further observations, neither of which was a gate condition. Plain containment holds up well on genuinely new cohorts, at 0.941 precision. And keyword matching reaches the same recall only by flagging 1 224 members, which is not a usable verification budget. Both engines missed the same 10 cases, including the whole `keepends` cohort, where `readline` and `readlines` had parameter lists too dissimilar to pass the locked 0.5 overlap threshold.

## Stopping rule, declared and applied

The previous plan committed us to state in advance what would make us stop rather than run a third variant. That condition is now met: a relation hypothesis built from an observed failure did not survive its first unseen corpus, and the simplest structural rule remains the strongest. **We stop adding relation types to this design.** Three cohorts and ten trials in one standard library is too thin a base for further tuning, and more variants on the same corpus family would be fitting rather than testing.

What survives is a modest, twice-measured claim: given one verified delta, same-container structure identifies about 60 % of the other members that later changed, at precision far above wording similarity and far above verifying everything. That is a usable triage signal for the stale-knowledge loop. It is not evidence for an elaborate world model.

The open work is the step the loop still lacks entirely: verify a model's claim against a live source, store the delta with its citation, and measure network calls per correct answer across a long series. Propagation can be revisited once that exists and can supply real deltas instead of signature diffs.

## Audit and reproduction

- Published artifacts: [`data/propagation-v2/`](data/propagation-v2/) — `lock.json`, `sealed-oracle.json`, `attempts.jsonl`, `analysis.json`.
- Lock A SHA-256: `dc8cc888dfc917d6b1e81e289bf041b0699c7c67ab3ad8e6a8a8e49abd221ac3`; sealed key SHA-256: `b522326061e3069d152e41541a8cf92cca8213e2c2dc755b82040a1b0784e40a`. Both were public before `attempts.jsonl` existed.
- Recompute without re-running: `python -m benchmarks.run_propagation score --dir research/data/propagation-v2`.
- The first study's published `analysis.json` still recomputes byte for byte under the extended code, which is checked before publication.
