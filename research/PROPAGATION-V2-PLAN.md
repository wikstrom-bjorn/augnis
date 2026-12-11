# Cross-container propagation on an unseen corpus

**Status of this hypothesis.** The [first propagation study](PROPAGATION-RESULT.md) showed typed structure leading on micro F1 while failing the declared gate, because its single relation — shared declaring container — found nothing in cohorts whose members live in different modules. This study tests the repair. The hypothesis was formed by looking at that failure, so it is only real evidence if the cohorts are new: the universe is drawn from a module set **disjoint from the first study's**, declared in code as `set-b` before freezing, and no cohort from it has been inspected.

**Declared relations.** The engine under test is `graph_crossing`: the previous containment-plus-parameter-profile rule, union two relations that cross container boundaries.

| Relation | Definition, fixed before the run |
|---|---|
| `same_container` | same declaring module or class and a 3.11 parameter-name overlap of at least 0.5 |
| `same_leaf` | identical final name segment declared in a different container |
| `shared_operation` | both 3.11 docstrings name the same dotted identifier, such as `os.lstat` |

`shared_operation` is restricted to dotted identifiers precisely so it is not prose similarity; that is what the `keyword` baseline measures, and the two must stay distinguishable.

**Everything else is unchanged.** Universe from 3.11 introspection, four separate interpreters, cohorts grouped mechanically by a parameter name that appeared after 3.11 with at least two members, one trial per cohort member revealing that member alone. The baselines are again `none`, `all`, `keyword`, plus the original `graph` so the contribution of the two new relations is visible rather than inferred.

**Double lock.** Lock A holds the universe, module set, engine list, thresholds, trial rule, gate, the name of the engine under test, and the SHA-256 of both source files. Lock B is the sealed cohort key, present in Lock A only as a digest, and `run` refuses to score a key that no longer matches it. Both are pushed to the public remote before the run.

**Gate and declared falsification condition.** `graph_crossing` must reach a strictly higher micro F1 than every other engine, including the original `graph`, and must not have lower recall than `keyword` in any cohort. A tie, a recall loss in any cohort, or an F1 that does not beat plain containment is a negative result and will be reported as one. If the new relations only add false flags, that is evidence that cross-module propagation needs relations we have not found rather than evidence that they do not exist. We will not substitute a metric chosen after seeing the numbers, and we will not run a third variant of this design without stating in advance what would make us stop.

**Known limits.** One language and one standard library; cohorts inside a run share a change, so trials are clustered and the counts are descriptive rather than a significance test. Signature changes remain a narrow proxy for documented knowledge going stale. A pass here would justify replication in a corpus that is not Python, not a general claim about world models.
