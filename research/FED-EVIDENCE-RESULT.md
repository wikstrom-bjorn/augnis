# Temporal evidence grounding: Federal Reserve pilot result

**No specific Augnis advantage demonstrated.** The versioned catalogue's guarded answer path outperformed both unguarded model arms, but tied a standalone scope-and-date rule on every case. The two tool arms received identical prompts and identical canonical candidates; credit the output guard, not improved model reasoning or superior evidence selection.

## Setup

[Protocol](FED-EVIDENCE-PLAN.md). Sixteen queries from seven dates and eight Fed releases; 14 answerable from the documents and two observed-rate queries with no supporting observation in the packet. Sources are linked from the lock. Numeric verification used [New York Fed Chart 1](https://resources.newyorkfed.org/medialibrary/media/markets/omo/omo2024-data.xlsx), separately withheld from model prompts. Historical dates and two related measures are not independent cases. No outside human adjudication and no general accuracy claim.

| Model | Arm | Grounded / 14 | Correct abstention / 2 | Unsupported / 16 | Invalid / 16 |
|---|---|---:|---:|---:|---:|
| Qwen 3.5 2B | Documents | 0 | 0 | 0 | 16 |
| Qwen 3.5 2B | Simple rule + model | 8 | 0 | 2 | 6 |
| Qwen 3.5 2B | Guarded catalogue + model | 14 | 2 | 0 | 0 |
| Twil 8B | Documents | 4 | 0 | 5 | 7 |
| Twil 8B | Simple rule + model | 9 | 1 | 5 | 1 |
| Twil 8B | Guarded catalogue + model | 14 | 2 | 0 | 0 |
| No model | Standalone rule | 14 | 2 | 0 | 0 |

No provider errors or missed answerable questions via explicit abstention; invalid outputs are separate and do not count as correct abstentions. In particular, 0/14 for Qwen with documents does not mean 14 demonstrated factual errors: none of its responses met the contract. The task-specific informative excerpts and deterministic extractor were provided equally to both tools; this does not evaluate ingestion from unrestricted source text. The guard corrected or replaced 8 Qwen and 6 Twil outputs under the contract. The standalone rule attained the same final values and citations without model calls. The gate for added value over that control did not pass.

## Audit and reproduction

- Published artifacts: [`data/fed-evidence-pilot-v2/`](data/fed-evidence-pilot-v2/) — `lock.json`, `attempts.jsonl`, `analysis.json`. Verified 96 completed local generations and 128 total records including repeated deterministic control rows (16 distinct control cases, not 32 independent results).
- Executed lock SHA-256: `af08ce3e8f08c06a59646649de7e7eaf60256354a058c082eff7ef01806a63f3`. Superseded `v1` received no inference; inspection caught spreadsheet binary-float display artifacts, and the oracle was rounded to the source's hundredth-of-a-percentage-point resolution before locking `v2`, with a tolerance check.
- Recompute without generation: `python -m benchmarks.fed_evidence_trial score --dir research/data/fed-evidence-pilot-v2`.

## Next discriminating test

This test was specified, pre-registered and run: see the [partial revision result](PARTIAL-REVISION-RESULT.md). Both engines tied at 152/152 with the guard applied equally, so the catalogue's contribution here remains unsupported.
