# External benchmark pilot: PrOntoQA-OOD ProofsOnly

Run against 24 official `test_example` items from [PrOntoQA-OOD](https://arxiv.org/abs/2305.15269): 12 three-hop and 12 five-hop examples, using the [locked protocol](PRONTOQA-PLAN.md). The input archive was fetched from the [upstream pinned commit](https://github.com/asaparov/prontoqa/tree/0a6412b6fddf46324a1cb96e066dd7b3d89b87d6) and checked by SHA-256. The original premise text and query were verified against the archive after inference. The gold proofs and the authors' in-context demonstrations were not sent to either model.

| Local model / arm | 3-hop | 5-hop | Total certified proof |
|---|---:|---:|---:|
| Qwen 2B alone | 2/12 | 0/12 | 2/24 |
| Qwen 2B + Augnis verification and graph fallback | 12/12 | 12/12 | 24/24 |
| Twil 8B alone | 2/12 | 0/12 | 2/24 |
| Twil 8B + Augnis verification and graph fallback | 12/12 | 12/12 | 24/24 |
| Standalone forward chaining, no Augnis or model | 12/12 | 12/12 | 24/24 |

A proof certificate succeeds only when its referenced original premises suffice to derive the query. All 48 model responses were structurally valid but each model supplied 22 insufficient premise sets. In case `3hop/example100`, one model proposed `[8,10,12,15,16]`, which did not prove the query; the graph supplied a certified set `[16,8,1,10]`. The simple rule engine proved every case with the same restricted logical semantics.

**Conclusion:** A verified symbolic fallback improves proof coverage over these two local models unaided on the sampled unary fragment. Exact ties with the plain symbolic control provide **no evidence of an advantage unique to Augnis**. This is not a full PrOntoQA-OOD score or a paper replication: the local prompts were zero-shot and we scored sufficient sets of numbered premises, not the authors' generated proof text. The selected files contain only provable questions and do not test false/unknown discrimination, source verification or changing facts.

The initial execution hit a terminal timeout after 43 recorded pairs, and recovery completed only the five missing pairs from the same lock. No recorded response was replaced. All 48 unique rows and the summary were then rechecked. Local archive (ignored by Git): `research/runs/prontoqa-ood-pilot-v1/`; recorded results in `complete-attempts.jsonl`. Lock SHA-256: `8d13e902c58c490946b46e769bc34f53fdb6f446e14f4837577cca9a49b23586`. Upstream dataset archive SHA-256: `0becba04e1e1eb80593709c6a3db2a46badd5587a29587ffaeb68ed5068c9de9`.

Next: test a benchmark or held-out extension that includes undecidable claims, distractors or evidence changes. Give the standalone reasoner access to the same current facts; test whether the catalog helps with evidence selection and versioned updates rather than crediting it merely for executing explicit rules.
