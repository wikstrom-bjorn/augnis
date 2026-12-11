import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from benchmarks.propagation_trial import ENGINES, cohorts, jaccard, score_trial
from benchmarks.run_propagation import canonical, code_hashes, run, trials


UNIVERSE = {
    'm.C.exists': {'container': 'm.C', 'params': [], 'doc': 'return true if the path exists'},
    'm.C.is_file': {'container': 'm.C', 'params': [], 'doc': 'return true if the path is a file'},
    'm.C.owner': {'container': 'm.C', 'params': [], 'doc': 'return the login name of the owner'},
    'm.C.glob': {'container': 'm.C', 'params': ['pattern'], 'doc': 'iterate over this subtree'},
    'm.C.rglob': {'container': 'm.C', 'params': ['pattern'], 'doc': 'iterate recursively'},
    'n.D.loads': {'container': 'n.D', 'params': ['s'], 'doc': 'deserialize a document'},
}
SIGNATURES = {
    11: {k: list(v['params']) for k, v in UNIVERSE.items()},
    12: {'m.C.exists': ['follow_symlinks'], 'm.C.glob': ['pattern', 'case_sensitive'],
         'm.C.rglob': ['pattern', 'case_sensitive'], 'm.C.is_file': [], 'm.C.owner': [], 'n.D.loads': ['s']},
    13: {'m.C.exists': ['follow_symlinks'], 'm.C.is_file': ['follow_symlinks'],
         'm.C.owner': ['follow_symlinks'], 'm.C.glob': ['pattern', 'case_sensitive'],
         'm.C.rglob': ['pattern', 'case_sensitive'], 'n.D.loads': ['s']},
}


class PropagationTest(unittest.TestCase):
    def test_cohorts_group_real_added_parameters_and_drop_singletons(self):
        found = cohorts(SIGNATURES)
        self.assertEqual(found, {
            'case_sensitive': {'m.C.glob': 12, 'm.C.rglob': 12},
            'follow_symlinks': {'m.C.exists': 12, 'm.C.is_file': 13, 'm.C.owner': 13},
        })
        self.assertNotIn('pattern', found)

    def test_engines_see_only_locked_structure_and_never_the_cohort(self):
        for name, engine in ENGINES.items():
            flagged = engine(UNIVERSE, 'm.C.exists')
            self.assertNotIn('m.C.exists', flagged)
            self.assertLessEqual(flagged, set(UNIVERSE))
            self.assertEqual(flagged, engine(UNIVERSE, 'm.C.exists'))
        self.assertEqual(ENGINES['none'](UNIVERSE, 'm.C.exists'), set())
        self.assertEqual(len(ENGINES['all'](UNIVERSE, 'm.C.exists')), 5)
        self.assertEqual(ENGINES['graph'](UNIVERSE, 'm.C.exists'), {'m.C.is_file', 'm.C.owner'})
        self.assertIn('m.C.is_file', ENGINES['keyword'](UNIVERSE, 'm.C.exists'))
        self.assertNotIn('n.D.loads', ENGINES['keyword'](UNIVERSE, 'm.C.exists'))

    def test_crossing_relations_reach_other_containers_without_dropping_containment(self):
        universe = dict(UNIVERSE,
                        **{'n.D.exists': {'container': 'n.D', 'params': ['p'], 'doc': 'unrelated wording here'},
                           'n.D.stat_user': {'container': 'n.D', 'params': ['p'], 'doc': 'calls os.lstat on path'},
                           'm.C.lstat_user': {'container': 'm.C', 'params': ['a', 'b'],
                                              'doc': 'wraps os.lstat for callers'}})
        flagged = ENGINES['graph_crossing'](universe, 'm.C.lstat_user')
        self.assertIn('n.D.stat_user', flagged, 'shared dotted operation must cross containers')
        self.assertNotIn('m.C.lstat_user', flagged)
        crossing = ENGINES['graph_crossing'](universe, 'm.C.exists')
        self.assertIn('n.D.exists', crossing, 'identical leaf name must cross containers')
        self.assertLessEqual(ENGINES['graph'](universe, 'm.C.exists'), crossing)

    def test_score_counts_precision_recall_against_sealed_truth(self):
        self.assertEqual(score_trial({'b', 'c'}, {'b', 'x'}), dict(true_positive=1, false_positive=1, false_negative=1))
        self.assertEqual(score_trial({'b'}, set()), dict(true_positive=0, false_positive=0, false_negative=1))
        self.assertEqual(jaccard(set(), set()), 1.0)
        self.assertEqual(jaccard({'a'}, set()), 0.0)

    def test_double_lock_rejects_an_edited_key_and_scores_an_intact_one(self):
        key = {'follow_symlinks': {'m.C.exists': 12, 'm.C.is_file': 13}}
        sealed = dict(cohorts=key, runtimes={'11': 'Python 3.11.0'}, baseline=11)
        lock = dict(universe=UNIVERSE, engines=sorted(ENGINES), hashes=code_hashes(),
                    oracle_sha256=sha256(canonical(sealed)).hexdigest())
        self.assertEqual([t['truth'] for t in trials(key)], [['m.C.is_file'], ['m.C.exists']])
        with tempfile.TemporaryDirectory() as raw:
            for name, body, ok in [('tampered', dict(sealed, cohorts={'x': {'a': 12, 'b': 13}}), False),
                                   ('intact', sealed, True)]:
                out = Path(raw) / name
                out.mkdir()
                (out / 'lock.json').write_text(json.dumps(lock))
                (out / 'sealed-oracle.json').write_text(json.dumps(body))
                if ok:
                    run(out)
                    analysis = json.loads((out / 'analysis.json').read_text())
                    self.assertEqual(analysis['engines']['graph']['micro']['recall'], 1.0)
                    self.assertIs(analysis['gate']['passed'], False)
                else:
                    with self.assertRaises(AssertionError):
                        run(out)
