# Verified revision — local engineering result v1

**The [locked gate](REVISION-TEST-PLAN.md) was met.** Ten simulated episodes were scored on the next job, not on the probe that supplied the evidence. The evidence came from a separate simulated instrument feed, not from a language model. The fixed digest registry, exact prompts, reference outcomes and source code hashes were locked before inference.

| Arm | Issued / valid | All-case Brier |
|---|---:|---:|
| Frozen catalog | 10/10 | 0.5000 |
| Accept bulletin without verification | 10/10 | 0.4000 |
| Evidence-gated revision | 6/10 | 0.1000 |
| `qwen3.5:2b` with the same observations in text | 10/10 | 0.2500 |

Four explicit abstentions receive probability 0.5 only for scoring; all six issued forecasts were correct. The verified policy recorded the three supported rule changes, did not accept any unsupported change, and abstained for conflicting, missing, wrong-version and untrusted/out-of-window evidence. The Qwen arm returned 0.5 in every case; all answers parsed. Forecasts were reproduced from the SQLite ledger by a separate Python process with no chat history or raw observations; the independent catalog entry was preserved. A separate unit test checked that changing a registered event after its digest was recorded did not permit a revision.

These are synthetic scenarios designed to probe the update policy, not a population sample. The test validates an implemented workflow under supplied provenance and verification rules; it does not demonstrate autonomous source discovery, real-world validation, transfer to another language model, or a graph-specific advantage over text memory with the same programmed verifier and executor. Uncertainty, abstention and source independence need their own real-world validation. Next: test whether verified premises from independent sources support a new, later-testable conclusion, and test a second language model on the same saved catalog.

Local audit archive (ignored by Git): `research/runs/evidence-revision-v1/`. Lock SHA-256: `31e4e1450249093248222a3638f8742bcba849441120427beeb56a6f37c1af6b`. The archive contains raw model outputs, prompts, evidence dispositions and the SQLite ledger.
