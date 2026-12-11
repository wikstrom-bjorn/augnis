# Published experiment data

This directory contains immutable copies of completed runs. It is **released evaluation data**, no longer a blind reserve. Do not tune against it and then report the same cases as held out. Private working archives, SQLite databases and any future sealed cases are not included.

| Run | Records | Scoring and interpretation |
|---|---:|---|
| [Development smoke run](transfer-smoke-01/) | 12 | [Report](../TRANSFER-SMOKE.md) |
| [Hand-authored mapping reserve](transfer-reserve-v1/) | 48 | [Report](../TRANSFER-RESERVE-RESULT.md) — stopped short of its positive-signal gate |
| [Symbolic execution](transfer-execution-v1/) | 12 | [Report](../TRANSFER-EXECUTION-RESULT.md) |
| [Hidden graph mapping](transfer-mapping-v1/) | 36 | [Report](../TRANSFER-MAPPING-RESULT.md) |
| [Evidence-gated revision](evidence-revision-v1/) | 10 | [Report](../REVISION-TEST-RESULT.md) |
| [Evidence composition](evidence-composition-v1/) | 24 | [Report](../COMPOSITION-RESULT.md) |
| [Programmatic handoff](programmatic-handoff-v1/) | 48 | [Report](../HANDOFF-RESULT.md) |
| [PrOntoQA-OOD certificates](prontoqa-ood-pilot-v1/) | 48 | [Report](../PRONTOQA-RESULT.md) — external benchmark; tied a standalone rule engine |
| [Federal Reserve temporal grounding](fed-evidence-pilot-v2/) | 128 | [Report](../FED-EVIDENCE-RESULT.md) — real sources; tied a standalone date rule |
| [pathlib partial revision](pathlib-partial-v1/) | 304 | [Report](../PARTIAL-REVISION-RESULT.md) — pre-registered; exact tie, no language model |
| [Single-delta propagation](propagation-v1/) | 60 | [Report](../PROPAGATION-RESULT.md) — double lock; structure led on F1, declared gate not met |
| [Cross-container propagation](propagation-v2/) | 50 | [Report](../PROPAGATION-V2-RESULT.md) — disjoint corpus; the added relations were worse than containment |
| [Live-verification delta loop](delta-loop-v1/) | 144 | [Report](../DELTA-LOOP-RESULT.md) — live PyPI source; gate passed but the model abstained on all 88 calls |
| [Verified answers only](verified-answers-v1/) | 129 | [Report](../VERIFIED-ANSWERS-RESULT.md) — elicitation pilot plus study; model 0/18 on presented facts, trace discipline 15/15 |
| [Verified answers, replication](verified-answers-v2/) | 336 | [Report](../VERIFIED-ANSWERS-V2-RESULT.md) — two models, two question types; PyPI cells 0/18 vs 18/18, release-tag cells lost to a rate limit |
| [Prospective forecasts](prospective-v1/) | 120 | [Commitment](../PROSPECTIVE-COMMITMENT.md) — **unresolved**; 40 questions resolving 2027-01-31 and 2027-03-31 |

The last three runs use real external sources rather than synthetic tasks. The PrOntoQA archive carries a `source-manifest.json` and model certificates instead of upstream question text, which stays with its original project.

`attempts.jsonl` contains the exact prompts and raw responses where a language model was called, plus the forecasts and scoring references. A record is not always a model call: some runs log separate deterministic arms or put several arms in one record. `lock.json` is the frozen input bundle in runs that had a lock; the development smoke run has a `manifest.json` instead. The run summaries are included and different studies do not necessarily use comparable metrics.

## Reproduction

Run from the repository root with the documented local Ollama model installed. Use fresh paths under `research/runs/`; do not overwrite published data. The four `freeze` invocations are offline with respect to inference: they query the local model identity and record the proposed exact inputs. The following `run` invocation refuses changes to the lock's inputs or code before inference.

```sh
python -m unittest discover -s tests -v
python -m benchmarks.transfer_smoke --model qwen3.5:2b --output research/runs/smoke-repeat
python -m benchmarks.transfer_reserve freeze --lock research/runs/reserve-repeat/lock.json
python -m benchmarks.transfer_reserve run --lock research/runs/reserve-repeat/lock.json --output research/runs/reserve-repeat/run
python -m benchmarks.transfer_execution freeze --dir research/runs/execution-repeat
python -m benchmarks.transfer_execution run --dir research/runs/execution-repeat
python -m benchmarks.transfer_mapping freeze --dir research/runs/mapping-repeat
python -m benchmarks.transfer_mapping run --dir research/runs/mapping-repeat
python -m benchmarks.evidence_revision freeze --dir research/runs/revision-repeat
python -m benchmarks.evidence_revision run --dir research/runs/revision-repeat
python -m benchmarks.fed_evidence_trial score --dir research/data/fed-evidence-pilot-v2
python -m benchmarks.run_partial_revision score --dir research/data/pathlib-partial-v1
```

The two `score` commands above recompute published summaries from stored artifacts without any inference. Re-running the Federal Reserve pilot end to end additionally needs its archived source documents, whose URLs and hashes are in that run's `lock.json`.

A reproduction against published cases checks the pipeline; it is not new independent evidence. Runtime/model changes can affect language-model output. The original model identity and settings are in each archive.
