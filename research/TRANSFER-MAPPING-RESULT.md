# Hidden mapping — result v1

**The locked engineering gate was met on the constructed reserve.** The new bounded matcher in `augnis/mapping.py` used the SQLite-backed `KnowledgeGraph` to find an exact, directed, relation-typed correspondence. It did not receive target-to-source bindings. The text control received the same relations phrased as statements and was allowed to abstain. A seeded shuffle served as a separate negative control. All selected bindings used the same exact rule executor.

| Method | Exact rule and roles | Correct abstention on no-fit | In-library probability MSE |
|---|---:|---:|---:|
| Typed graph match | 9/9 | 3/3 | 0.000000 |
| Text-only matching (`qwen3.5:2b`) | 0/9 | 3/3 | 0.168883 |
| Shuffled selection | 0/9 | 0/3 | 0.371759 |

Qwen returned eight explicit abstentions and one incorrect mapping on the nine in-library cases. All 12 text answers satisfied the format; there were no provider errors. The pre-specified 0.5 fallback for missing predictions is included in MSE only. For example, the reef sensor target matched rule `M1` with roles `(A,B,D,C)` and the executor returned `262/625`, equal to the offline oracle. In each of the three no-fit cases the structural matcher found zero candidates and did not publish a prediction.

The [design](TRANSFER-MAPPING-PLAN.md), ordered inputs, exact model prompts, code hashes and model settings were frozen before inference. All 36 arm records were checked against the lock and the metrics recomputed. The eight-test suite passed; Python emitted pre-existing SQLite connection lifecycle warnings from `KnowledgeGraph` that should be resolved before larger runs. The benchmark is local only; archive `research/runs/transfer-mapping-v1/`, lock SHA-256 `edb4a4a3f830bf6e5a9aca5aa285be6b05fddeb5d3c401be88fa1eefbb9cd81d`.

## Limit

The matching rule is deliberately aligned with how the reserve was constructed: nine exact graph relabelings and three non-isomorphic controls. This validates the graph-to-forecast wiring for that task. It does not show graph extraction from real descriptions, robustness to missing or noisy edges, causal discovery, invention of novel rules, or an advantage over stronger text or tool-augmented baselines. This run does not exercise the existing tau similarity scorer or graph revision.

Next: test a frozen candidate graph against a revisable one. Reveal a later observation that invalidates a plausible binding, require a recorded structural revision or abstention, and score a **subsequent** target outcome. Separately test missing edges and multiple possible bindings before making any claim about robust bisociation.
