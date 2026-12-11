# Verified answers only: elicitation pilot and study design

**Principle under test.** Nothing is presented as fact unless it carries a complete trace: the question asked, the source URL, the fetch time, a hash of the source response, and the verified value. Model confidence grants nothing. A model claim without a trace may be returned only as an explicitly unverified claim, and never enters the store. The code enforces this — `VerifiedStore` refuses a record with any missing trace field, and a record that fails the completeness check cannot answer a question.

**Why a pilot comes first.** The [previous run](DELTA-LOOP-RESULT.md) failed as a test because the model abstained on all 88 calls, so no stale belief existed to correct. Choosing a question type after seeing that would be tuning. This pilot therefore measures one thing only — willingness to commit to an answer — and the study's model and question type are selected from it by a rule locked before the pilot runs.

**Pilot.** Three installed models (`twil-8b-balanced`, `phi3:14b`, `qwen3.5:2b`) and three question types: the latest PyPI version, the latest GitHub release tag, and the SPDX licence of a package. Five items per type, **disjoint from the study items**, verified mechanically as disjoint before any call. The pilot scores no answer against any truth; an answer is `committed`, `abstained` or `invalid` under the strict one-key contract.

**Locked selection rule.** Pick the model and question type with the highest commit rate among the types whose values change — PyPI version and GitHub release — breaking ties by the lower invalid rate and then alphabetically. The study proceeds only if that commit rate is at least 0.5. Otherwise the study is **blocked** and reported as such, and the honest next step is a model that will commit, not a looser prompt. Licence is included in the pilot because it is a stable fact the model may know and be right about, but it cannot select the study: a type that never changes cannot test staleness.

**Study, to be frozen only after the pilot.** The selected model answers a mixed series over held-out items under four policies, then an offline phase with the network denied.

| Policy | Behaviour |
|---|---|
| `model_only` | presents every valid claim as fact, no verification |
| `abstain_only` | presents only what is already in the store; never verifies |
| `verify_every_answer` | verifies on every question, stores the trace, never reuses it |
| `verified_store` | answers from a complete trace when present, otherwise verifies and stores |

The series includes an item whose source cannot resolve, declared in advance, so that the unverifiable path is exercised: there the trace policies must return an unverified claim or nothing, never a fact.

**Amendment made before the study ran, after the pilot.** At study freeze, a second locked item turned out to have no resolvable source: `django/django` publishes no GitHub "latest release". No locked item was substituted or removed — the harness now requires the declared probe to be *among* the unresolvable items instead of being the only one, so the study keeps every item from the published pilot lock and simply records two unverifiable cases. This amendment was committed before any study inference.

**Primary measure.** Not cost, but **claims presented as fact that disagree with the source**, reported against **coverage** — the share of questions answered authoritatively at all. The trace policies should reach zero presented errors *by construction*; that is a construction check, not a discovery, and will be reported as such. The informative numbers are how much coverage the discipline costs against `model_only`, and how much of that coverage `verified_store` recovers from the store without a new fetch.

**Declared falsification condition for the study.** `verified_store` must show zero presented errors, strictly higher coverage than `abstain_only`, and fewer verifications than `verify_every_answer` at equal coverage. In addition, `model_only` must present at least one wrong fact — if it does not, the question set did not exercise staleness and the study is **inconclusive**, not a success. We will not reinterpret an inconclusive run as support.

**Known limits.** Local models only, two live sources, one language ecosystem, and a controlled offline denial rather than a deployment. Version and tag strings are easy to verify exactly; nothing here speaks to claims that need judgement to check.
