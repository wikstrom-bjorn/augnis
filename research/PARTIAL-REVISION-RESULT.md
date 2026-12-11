# Partial revision with equally guarded answers: pathlib result

**Tie. The pre-registered falsification condition is met.** Both engines answered **152/152** cases with the exact value or status and the exact source set, including all four abstention controls, and neither produced a wrong substantive answer. Under the criterion published before the run, the versioned catalogue added nothing beyond per-field temporal filtering on this task.

## Setup

[Pre-registered protocol](PARTIAL-REVISION-PLAN.md), pushed to `main` as `90dd64351b97377a793e2d9bf23fdc0d500221a2` before the harness was executed. Real partial revisions from the CPython reference: `follow_symlinks` was added to `Path.exists` in 3.12 and to `Path.is_file`/`Path.is_dir` in 3.13, so each change alters one field of a prior rule without replacing sibling methods or the default symlink behaviour. 144 factorial cases over four minor versions, three methods, two calling modes and six fixture path types, plus eight withheld-evidence and contradiction controls. The answer key came from invoking the actual methods under four separate CPython builds (3.11.18, 3.12.16, 3.13.18, 3.14.10), never from either engine.

| Arm | Cases | Exact value or status | Exact provenance | Jointly correct | Correct abstention | Wrong substantive answer |
|---|---:|---:|---:|---:|---:|---:|
| Flat per-field temporal rules | 152 | 152 | 152 | 152 | 4/4 | 0 |
| Versioned indexed catalogue | 152 | 152 | 152 | 152 | 4/4 | 0 |

Both arms were identical across every subgroup: 78 two-source cases, 36 three-source cases requiring a link target, 30 unsupported-keyword cases, and the 8 stress controls. No language model participated, so this measures the evidence stage alone.

## Interpretation

The declared conclusion stands as written before the run. Together with the [PrOntoQA-OOD tie](PRONTOQA-RESULT.md) against a standalone rule engine and the [Federal Reserve tie](FED-EVIDENCE-RESULT.md) against a date-and-scope rule, **no experiment with a fair control has yet supported a specific advantage for the structured catalogue.** The project's supported claim is narrower than its original framing: Augnis demonstrably protects canonical values and provenance from being rewritten by a model, and symbolic execution demonstrably beats unaided local models on these tasks. Neither result requires a typed, versioned knowledge graph.

Scope limits: a tie on a small, well-behaved corpus does not prove the designs are equivalent in general. The factorial questions share rules and fixtures and are not independent draws, there was no blind external adjudication, and scan counters were recorded but are not timing measurements. A catalogue could still matter for corpus sizes, write patterns, or conflict structures this task does not exercise — that would require its own pre-registered test rather than a reinterpretation of this one.

## Audit and reproduction

- Published artifacts: [`data/pathlib-partial-v1/`](data/pathlib-partial-v1/) — `lock.json`, `attempts.jsonl`, `analysis.json`.
- Lock SHA-256: `3f891547c2771889a7a27ea83a50406be14577a09ce41ea17ee35da2cdf469b4`, created before either arm ran and checked for the absence of attempt data.
- Recompute without re-running: `python -m benchmarks.run_partial_revision score --dir research/data/pathlib-partial-v1`.
