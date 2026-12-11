# Independent premises and model handoff — result v1

**Composition gate met; portability gate met for Qwen, not for Twil.** The [prospective plan](COMPOSITION-PLAN.md), eight synthetic cases, source registry, seed, code and exact local model identities were locked before inference. No source contained the combined conclusion. Each supplied a separate marginal distribution; the test assumed independence and supplied hand-authored bridge rules. The two independent simulator feeds had registered digests. The symbolic result matched the separately implemented ticket simulator on all eight cases. All 32 dependence controls withheld the conclusion (missing X, missing Y, tampered record, or shared origin).

| Model and condition | Valid | Exact within 0.000001 | MSE against exact event probability |
|---|---:|---:|---:|
| `qwen3.5:2b`, premises only | 8/8 | 0/8 | 0.0450625 |
| `qwen3.5:2b`, saved derivation | 8/8 | 7/8 | 0.0012500 |
| `twil-8b-balanced:latest`, premises only | 8/8 | 0/8 | 0.0723375 |
| `twil-8b-balanced:latest`, saved derivation | 8/8 | 1/8 | 0.0423250 |

Both models received identical catalog projections per arm, rendered from the same SQLite file in fresh processes. No conversation or prior model response was passed. Twil returned 0.35 in seven handoff cases. That was the format example in the common instruction; copying is a plausible hypothesis, not a result of a controlled intervention. The handoff arm deliberately exposes the stored probability, so it tests faithful use of an existing result, not reasoning from scratch. Open-ended regeneration of catalog probabilities is not a reliable portability interface in this test.

The 32 model outputs were recorded and hashed before the eight fixed-seed future outcomes were generated. Neither prompt used the future outcomes or the independently produced oracle values. The handoff prompt used the catalog's own derived value. On this single finite draw, Brier was 0.3020 for the exact symbolic probabilities and 0.2500 for constant 50%; this illustrative scoring does not support a calibration claim. Exact-probability MSE is the main diagnostic here.

## Next

Make the verified probability, source IDs and snapshot identifier a programmatic return value. Let the language model explain the result, not regenerate the authoritative number. Test fidelity across both models on a new reserve; use a placeholder or schema-only prompt as a separate test of the example-copying hypothesis. This does not yet test experimental discovery of a new bridge rule, extraction from real sources or real-world calibration.

Local audit archive (ignored by Git): `research/runs/evidence-composition-v1/`. Lock SHA-256: `64c669d2243757ad91c9e998141654da3f704098bbaef0fcfa7642588dceeaa5`. Forecast commitment SHA-256: `f62639c976e42c3a4fb3817459be05c98625096cc18195eb14ba3c7a74fea747`. All 32 rows, prompts shared across models, source code hashes, outcome timing and scores were verified from stored artifacts.
