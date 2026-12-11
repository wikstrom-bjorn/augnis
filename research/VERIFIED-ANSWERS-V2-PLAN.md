# Verified answers, replication with a phase-scoped cost condition

**Why this run exists.** The [first verified-answer study](VERIFIED-ANSWERS-RESULT.md) found that a willing model presented 18 facts and got none right, while a trace requirement produced 15 correct facts and no wrong ones on half the verifications. It was recorded as a **non-pass** because one condition demanded coverage *equal* to verifying every question, and the store exceeded it by answering offline. That condition was mis-specified by me, and it was not re-scoped after the fact. This replication fixes the specification in advance and tests whether the result holds beyond one model and one question type.

**What changes.** The cost condition is **phase-scoped**: equal coverage in the online phase, where both policies can reach the source, with strictly fewer verifications there. Total coverage may exceed the always-verify arm; that is the point of a store and is no longer treated as a failure.

**What is held constant.** The trace requirement, the four policies, the strict one-key contract, and the rule that nothing without a complete trace may be presented as fact.

**Design.** Two models, `phi3:14b` and `qwen3.5:2b`, crossed with two question types, latest GitHub release tag and latest PyPI version: four cells. Each cell uses six items plus one declared probe whose source cannot resolve, all **unseen in the first study and its pilot**, checked mechanically against the published v1 pilot lock. 14 online questions then 7 offline per policy per cell, so 336 answers in total. Sealed truth is fetched at freeze and present in the lock only as a digest.

**Gate, per cell.** `verified_store` must present zero wrong or unsourced facts, cover strictly more than pure abstention, match `verify_every_answer` on online coverage, and use strictly fewer online verifications. A cell counts as informative only if `model_only` presents at least one wrong fact there; a cell where the model happens to be right did not test the problem and is excluded rather than counted as a win. **The study passes only if every informative cell passes and at least three of the four cells are informative.**

**Declared in advance.** Zero wrong facts under a trace requirement remains a construction check, not a discovery. The informative quantities are how often the unguarded model is wrong, how much coverage the discipline costs, and how much verification the store saves. If the model turns out to be mostly right on these items, the correct conclusion is that the replication was uninformative — not that the discipline is unnecessary.

**Known limits.** Two local models, two question types, two live sources, 7 items per cell, and a controlled offline denial. Release tags and version strings are exact and easy to verify; nothing here extends to claims needing judgement. The code lives in a separate module so the published v1 artifacts keep recomputing unchanged, and that is verified before publication.
