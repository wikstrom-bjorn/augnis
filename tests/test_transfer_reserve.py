import unittest
from collections import Counter

from benchmarks import transfer_reserve as reserve
from benchmarks.transfer_smoke import ARMS, dev_cases


class ReserveTest(unittest.TestCase):
    def test_balanced_unseen_families_use_identical_facts(self):
        cases = reserve.reserve_cases()
        self.assertEqual(len(cases), 16)
        self.assertFalse({x.family for x in cases} & {x.family for x in dev_cases()})
        self.assertEqual(Counter((c.family, c.outcome) for c in cases),
                         {(f, y): 2 for f in reserve.FAMILIES for y in (False, True)})
        for c in cases:
            prompts = [reserve.prompt_for(c, arm) for arm in ARMS]
            self.assertTrue(all(c.facts in prompt and reserve.SOURCE in prompt for prompt in prompts))
            self.assertEqual(len(set(prompts)), 3)

    def test_gate_requires_cross_family_support_and_coverage(self):
        def make_rows(powers, missing=None):
            return [dict(family=f, case_id=f'{f}-{i}', outcome=bool(i % 2), arm=a,
                         probability=None if (f, i, a) == missing else (
                             float(i % 2) if a == 'correct_mapping' and f in powers else 0.5))
                    for f in reserve.FAMILIES for i in range(4) for a in ARMS]
        self.assertEqual(reserve.analyze(make_rows(reserve.FAMILIES[:1]))['decision'], 'not_met')
        self.assertEqual(reserve.analyze(make_rows(reserve.FAMILIES[:3]))['decision'], 'positive_signal')
        rows = [r for r in make_rows(reserve.FAMILIES) if not (
            r['family'] == reserve.FAMILIES[0] and r['case_id'].endswith(('-0', '-1'))
            and r['arm'] == 'facts')]
        self.assertEqual(reserve.analyze(rows)['decision'], 'insufficient_coverage')
