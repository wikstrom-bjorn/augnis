# Single-delta propagation result

**Gate not met, but the first directional signal in this project.** Typed structure gave the best overall flagging quality of the four engines — micro F1 **0.364** against 0.283 for docstring keywords, 0.007 for flagging everything and 0 for flagging nothing. It still failed the pre-registered condition, because one cohort exposed a specific structural blind spot where keywords won outright. Under the rule published before the run, that counts as a negative result.

## Result

[Pre-registered protocol](PROPAGATION-PLAN.md), both locks pushed as `1d6b94f12afaa956539d096aa981a5473847ae63` before the run. 752 universe members from 3.11, 5 cohorts, 15 trials, 60 engine answers.

| Engine | Precision | Recall | Micro F1 | Flagged correctly | False flags | Missed |
|---|---:|---:|---:|---:|---:|---:|
| Flag nothing | 0 | 0 | 0 | 0 | 0 | 42 |
| Flag everything | 0.004 | 1.00 | 0.007 | 42 | 11 223 | 0 |
| Docstring keywords | 0.225 | 0.381 | 0.283 | 16 | 55 | 26 |
| Typed structure | 0.257 | 0.619 | **0.364** | 26 | 75 | 16 |

Gate checks: higher micro F1 than every baseline — **yes**. No cohort recall below keywords — **no**.

## Where structure won and where it failed

Structure won where a change stayed inside one declaring container: it recovered `recurse_symlinks` perfectly (`Path.glob` → `Path.rglob`), and reached 0.667 recall on the six-member `follow_symlinks` cohort against 0.267 for keywords. Those are genuine predictions across releases — observing `Path.exists` in 3.12 flags `is_file`, `is_dir`, `owner` and `group`, which actually changed in 3.14.

It failed exactly where the pre-registered rule says it should be penalised. Two cohorts span container boundaries: `follow_symlinks` also includes `shutil.chown`, and `show_group` consists of `traceback.format_exception_only` together with the identically documented `TracebackException.format_exception_only`. The locked structural rule requires a shared declaring container, so it flagged nothing in that second cohort while keywords, reading near-identical docstrings, found both members. Structure that encodes only containment cannot see a mechanism that recurs across modules — which is precisely the kind of relation the project's own premise claims to capture.

## Interpretation

This does not establish that a world model earns its place in the stale-knowledge loop; the declared gate was not met and we are not substituting a metric chosen afterwards. What it does establish is narrower and still useful: on real library evolution, a single verified delta carries information about what else went stale, and a typed relation recovered more of it than wording similarity while flagging two orders of magnitude fewer members than verifying everything. Flagging everything attains perfect recall and is the honest reminder that recall alone is worthless here — 11 223 false flags is the whole verification budget.

Limits: five cohorts and fifteen trials, with trials inside a cohort sharing one change, so these are descriptive counts and not a significance test. One language and one standard library. Signature changes are a narrow proxy for documented knowledge going stale. The container rule is one structural hypothesis among many, and its failure is evidence about that rule, not about typed structure in general.

## What this says about the next step

The next pre-registered study should keep this design and add relation types that cross containers — shared parameter semantics, documented delegation between a function and the method that wraps it, shared underlying system call — and must declare them before seeing any cohort. Verifying that cross-container propagation closes the `show_group` gap without inflating false flags elsewhere is a sharper test of the premise than anything run so far.

## Audit and reproduction

- Published artifacts: [`data/propagation-v1/`](data/propagation-v1/) — `lock.json`, `sealed-oracle.json`, `attempts.jsonl`, `analysis.json`.
- Lock A SHA-256: `dc54f85dea1ebe78f77ed36314a5821106e2ff13e16dfd7686f7c49fd8df3022`; sealed key SHA-256: `bbf4047bd033e21b050c6952ba1d7885344cf330a15f1e25455b94bcf685cd53`. Both were public before `attempts.jsonl` existed, and `run` refuses to score a key that no longer matches the digest in Lock A.
- Recompute without re-running: `python -m benchmarks.run_propagation score --dir research/data/propagation-v1`.
