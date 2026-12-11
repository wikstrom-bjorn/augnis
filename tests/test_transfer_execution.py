import unittest
from fractions import Fraction

from benchmarks import transfer_execution as study


class ExecutionTest(unittest.TestCase):
    def test_exact_execution_matches_process_oracle_on_fresh_families(self):
        cases = study.cases()
        self.assertEqual(len(cases), 12)
        self.assertEqual(len({case.family for case in cases}), 3)
        differs = set()
        for case in cases:
            with self.subTest(case=case.id):
                oracle = study.oracle(case)
                self.assertIsInstance(oracle, Fraction)
                self.assertTrue(0 < oracle < 1)
                self.assertEqual(study.execute(case), oracle)
                if study.execute(case, reverse=True) != oracle:
                    differs.add(case.family)
        self.assertEqual(differs, {case.family for case in cases})

    def test_gate_requires_cross_family_improvement_and_valid_answers(self):
        def make_rows(powers, omit=None):
            return [dict(family=f, oracle=0.25, symbolic=0.25, reversed_binding=0.5,
                         prompt_only=None if f == omit else 0.75 if f in powers else 0.25)
                    for f in study.RULES for _ in range(4)]
        families = tuple(study.RULES)
        self.assertEqual(study.score(make_rows(families[:1]))['decision'], 'not_met')
        self.assertEqual(study.score(make_rows(families[:2]))['decision'], 'positive_signal')
        self.assertEqual(study.score(make_rows(families, families[0]))['decision'], 'insufficient_coverage')
