# Programmatic handoff — result v1

**The locked [engineering gate](HANDOFF-PLAN.md) was met.** A new read-only catalog adapter returns the exact probability, numerical value, case ID, source IDs/digests and pinned snapshot hash. The model may only choose an explanation focus; a deterministic renderer writes the explanation from the verified snapshot. If the selection is invalid or absent, the default explanation keeps all forecast fields unchanged.

| Local model | Protected probability | Protected provenance | Correct explanation focus | Direct regeneration control |
|---|---:|---:|---:|---:|
| `qwen3.5:2b` | 8/8 | 8/8 | 8/8 | 8/8 |
| `twil-8b-balanced:latest` | 8/8 | 8/8 | 8/8 | 8/8 |

All 40 malformed or missing model-response controls preserved the canonical forecast fields. All eight modified snapshots were rejected. All eight canonical probabilities matched the independently implemented oracle. The direct-regeneration control also copied the numbers correctly in this run, so there is no observed numerical accuracy gain over it on these cases. Unlike the prior composition trial, the direct-regeneration prompt had no numeric formatting example and explicitly asked the model to copy the value; this was not a randomized comparison of prompt changes or test cases.

The result concerns separation of authority from presentation, not unconstrained explanation quality, better reasoning, source truth, or real-world forecasting. The adapter verifies integrity relative to a trusted caller-supplied snapshot hash; it does not establish that the facts in the snapshot describe the world correctly.

Reproduce locally with installed Ollama models:

```sh
python -m benchmarks.handoff_trial freeze --dir research/runs/programmatic-handoff-repeat
python -m benchmarks.handoff_trial run --dir research/runs/programmatic-handoff-repeat
```

[Published synthetic audit artifacts](data/programmatic-handoff-v1/). Lock SHA-256: `acd5d8dca0c60f1a13ced3e3d9d14143be042fbfd4d74dca1e7ce7a3ac3e5f56`.
