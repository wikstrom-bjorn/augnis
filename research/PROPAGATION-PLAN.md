# Single-delta propagation: does structure predict what else went stale?

**Thesis under test.** A model's knowledge is permanently stale relative to what has been published, so a verified difference should be stored once and reused. This study tests the step that makes a world model necessary rather than decorative: given **one** verified delta, can typed structure identify which other beliefs are now suspect? Propagation must raise doubt only; asserting a new fact still requires its own verified source, so the cost of a false flag is a wasted verification, not a corrupted record.

**Domain and sealed key.** Real CPython standard-library evolution across 3.11 → 3.14, introspected from four separate interpreters. The universe is every public routine and method whose signature was readable in 3.11, with its 3.11 parameter list, declaring container, and 3.11 docstring. The answer key is derived mechanically: members are grouped into cohorts by a parameter name that appeared after 3.11 (for example `follow_symlinks`), keeping cohorts with at least two members. No human judgement enters the key, and the engines never read it.

**Trials.** One trial per cohort member. Reveal that single member as the observed delta, let the engine flag any other universe member as possibly stale, and score the flags against the cohort's remaining members. Cohort members changed in different releases, so a correct flag is a genuine prediction about a later change rather than a restatement of the revealed one.

| Engine | What it may use |
|---|---|
| `none` | flags nothing — the cost of never propagating |
| `all` | flags the whole universe — the cost of verifying everything |
| `keyword` | 3.11 docstring token overlap with the revealed member, fixed threshold |
| `graph` | typed structure: same declaring container and a matching 3.11 parameter profile |

**Double lock.** Lock A (`lock.json`) holds the universe, engine list, thresholds, trial rule, gate and the SHA-256 of both engine source files. Lock B is the sealed key, present in Lock A only as a SHA-256 digest; `run` refuses to score if the key no longer matches that digest. Both are pushed to the public remote before the run, so neither the thresholds nor the key can be adjusted after seeing a result.

**Gate and declared falsification condition.** The `graph` engine must reach a strictly higher micro F1 than `none`, `all` and `keyword`, and must not have lower recall than `keyword` in any cohort. Anything else — including a tie — is a negative result and will be reported as one: it would mean propagation here is explained by wording similarity or by flagging everything, and that the world model earns no place in the Larynx loop on this evidence. We will not substitute a metric chosen after seeing the numbers.

**Known limits.** Trials within a cohort share the same change and are not independent, so the counts are descriptive and not a significance test. One language, one standard library, five cohorts and fifteen trials. Signature changes are a narrow proxy for "documented knowledge that went stale". A structural win here would justify one further pre-registered replication in an unrelated corpus, not a general claim about world models.
