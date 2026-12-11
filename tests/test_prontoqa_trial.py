import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks import prontoqa_trial as study


class ProntoQATrialTest(unittest.TestCase):
    def test_graph_and_forward_prove_explicit_negation_but_not_its_positive(self):
        facts = 'Every rompus is a zumpus. Zumpuses are not cold. Fran is a rompus. Each numpus is cold.'
        parsed = study.parse(facts, 'Prove: Fran is not cold.')
        with TemporaryDirectory() as tmp:
            self.assertTrue(study.checked(parsed, study.graph_certificate(parsed, Path(tmp))))
        self.assertTrue(study.checked(parsed, study.forward_certificate(parsed)))
        self.assertFalse(study.checked(parsed, [1, 2]))
        other = study.parse(facts, 'Prove: Fran is cold.')
        self.assertIsNone(study.forward_certificate(other))

    def test_strict_ids(self):
        self.assertEqual(study.parse_certificate('{"premise_ids":[3,1]}', 3), [3, 1])
        for raw in ('{"premise_ids":[true]}', '{"premise_ids":[4]}', '{"premise_ids":[1,1]}',
                    '{"premise_ids":[1],"premise_ids":[2]}', '3 and 1'):
            self.assertIsNone(study.parse_certificate(raw, 3))
