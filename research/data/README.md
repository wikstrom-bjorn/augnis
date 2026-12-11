# Published synthetic experiment data

This directory contains immutable copies of completed runs. It is **released evaluation data**, no longer a blind reserve. Do not tune against it and then report the same cases as held out. The original cases, prompts and model responses concern synthetic tasks only. Private working archives, SQLite databases and any future sealed cases are not included.

| Run | Records | Scoring and interpretation |
|---|---:|---|
| [Development smoke run](transfer-smoke-01/) | 12 | [Report](../TRANSFER-SMOKE.md) |
| [Hand-authored mapping reserve](transfer-reserve-v1/) | 48 | [Report](../TRANSFER-RESERVE-RESULT.md) — stopped short of its positive-signal gate |
| [Symbolic execution](transfer-execution-v1/) | 12 | [Report](../TRANSFER-EXECUTION-RESULT.md) |
| [Hidden graph mapping](transfer-mapping-v1/) | 36 | [Report](../TRANSFER-MAPPING-RESULT.md) |
| [Evidence-gated revision](evidence-revision-v1/) | 10 | [Report](../REVISION-TEST-RESULT.md) |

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
```

A reproduction against published cases checks the pipeline; it is not new independent evidence. Runtime/model changes can affect language-model output. The original model identity and settings are in each archive.
