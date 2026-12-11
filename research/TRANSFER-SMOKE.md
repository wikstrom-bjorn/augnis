# Mechanism transfer — development run 01

This is a wiring check, not a held-out result or a calibration study. The mappings were hand-authored; the Augnis retrieval engine was not called. No iterative revision was tested.

## Reproduction

Run from the repo root with local Ollama, the installed `qwen3.5:2b` model and a directory that does not yet exist:

```sh
python -m unittest discover -s tests -v
python -m benchmarks.transfer_smoke --model qwen3.5:2b --output research/runs/transfer-smoke-repeat
```

Run 01 used Ollama `0.40.21`, model digest `0689d44085e06d165161a8a9a1731344278cfb5aade63a3c3dbdb48ab54b130a` and fixture SHA-256 `c8d7f8b990da156573ee6545511904779021b6b9ffc6e3c58f496599c251c488`. The local archive `research/runs/transfer-smoke-01/` contains the exact prompts, raw answer text, manifest and summary. Development rows contain generated scenario facts; the model never receives their outcome field.

## Observed results

| Condition | Valid answers | Matched Brier |
|---|---:|---:|
| Facts only | 4/4 | 0.2075 |
| Correct mapping | 4/4 | 0.0050 |
| Wrong mapping | 4/4 | 0.2075 |
| Constant 50% | — | 0.2500 |

All of the observed difference came from one permit scenario (the shorter review was not the bottleneck, so the outcome was No). The correct mapping reduced P(Yes) from 0.9 to 0; the other three forecasts were identical across conditions. The supplied target facts already specify the dependency structure, so this run probes whether the hand-authored analogy helps the model use those facts, not whether the model or Augnis discovers a novel mechanism. The two mechanical rule families and the answer template are now exposed development material, not reserved test data.

Next: define a family-level reserve and a frozen scoring plan before exposing that reserve to any model. Keep the mapping-quality test and the graph-revision test separate.
