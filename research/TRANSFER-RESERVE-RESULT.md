# Mechanism transfer — reserve v1 result

**Decision: the locked positive-signal gate was not met.** Run entirely on local Ollama, `qwen3.5:2b`. This tests hand-authored mapping hints, not Augnis's automatic retrieval or graph revision.

The [plan](TRANSFER-RESERVE-PLAN.md), code hashes, inference settings and exact prompts were locked before the first inference. The experiment included 16 synthetic cases across four new rule families. All 48 attempts produced valid probability objects, with no retries. An independent verification matched every logged prompt and outcome against the lock and recalculated scores from the raw responses.

| Family | Matched cases | Facts alone | Correct mapping | Wrong mapping |
|---|---:|---:|---:|---:|
| Quorum | 4 | 0.2150 | 0.2075 | 0.2075 |
| Capacity | 4 | 0.4075 | 0.4075 | 0.4075 |
| Parity | 4 | 0.2500 | 0.2500 | 0.2500 |
| Reachability | 4 | 0.5000 | 0.5000 | 0.5000 |
| Macro Brier | 16 total | 0.343125 | 0.341250 | 0.341250 |

Constant 50% yielded 0.250000. The correct mapping's gain over facts alone was 0.001875 (gate: at least 0.05); its gain over the wrong mapping was 0. Correct mapping beat both controls in 0/4 families (gate: at least 3/4). All probabilities were identical between the two mapped arms on every case. The one change versus facts alone was a probability shift in the quorum family.

This setup gives no evidence that simply naming the correct source mechanism helps this model on the chosen tasks. It does not answer whether a system that **computes** from relations or uses more explicit role correspondences would help. The next comparison should isolate symbolic execution from prompt hints and test it on a fresh reserve; do not tune against these results and treat a rerun as held out.

Local audit trail (ignored by Git): `research/runs/transfer-reserve-v1/lock.json` and `research/runs/transfer-reserve-v1/run/`. Lock SHA-256: `cce1df379695a2e78a98cfc1e1672deac2f6ee91b1d7a3ed47dcb956f980fbe5`.
